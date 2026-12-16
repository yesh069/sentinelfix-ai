import json
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from contextlib import closing
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field

load_dotenv()
import repository as git
import provider
import sandbox
from cases import cases, proposal

app = FastAPI(docs_url=None, redoc_url=None)
admin = os.getenv("ADMIN_KEY", "")
if git.repo and (len(admin) < 32 or not git.token):
    raise RuntimeError("Connected mode requires ADMIN_KEY and GITHUB_TOKEN")
target = git.repo or "Local simulation"
Path("data").mkdir(exist_ok=True)
db = os.getenv("SF_DB", "data/incidents.db")
lock = threading.RLock()


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        if request.headers.get("x-console") != "1":
            return JSONResponse({"detail": "Console header required"}, 403)
        if admin and not secrets.compare_digest(
            request.headers.get("authorization", "").encode(),
            ("Bearer " + admin).encode(),
        ):
            return JSONResponse({"detail": "Admin key required"}, 401)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'"
    )
    response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


def now():
    return datetime.now(timezone.utc).isoformat()


def all_rows():
    with closing(sqlite3.connect(db)) as c:
        c.execute(
            "CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, payload TEXT)"
        )
        return [
            json.loads(r[0])
            for r in c.execute("SELECT payload FROM incidents ORDER BY id DESC")
        ]


def save(d, event):
    d["audit"].append(dict(time=now(), event=event, state=d["state"]))
    with closing(sqlite3.connect(db)) as c:
        c.execute(
            "INSERT OR REPLACE INTO incidents VALUES(?,?)", (d["id"], json.dumps(d))
        )
        c.commit()
    return d


def get(i):
    for d in all_rows():
        if d["id"] == i and d["target"] == target:
            return d
    raise HTTPException(404, "Incident not found")


class Input(BaseModel):
    case: str = ""
    log: str = Field("", max_length=32000)


@app.post("/api/incidents")
def create(body: Input):
    with lock:
        matches = [
            k
            for k, v in cases.items()
            if v[3].split()[0].lower() in body.log.lower()
            or k + ".py" in body.log.lower()
        ]
        key = body.case or (matches[0] if len(matches) == 1 else "")
        if key and key not in cases:
            raise HTTPException(422, "Invalid scenario")
        title, severity, cwe, log = (
            cases[key][:4]
            if key
            else ("Unrecognized incident", "Unknown", "", "No unique fixture match")
        )
        rows = all_rows()
        i = rows[0]["id"] + 1 if rows else 101
        return save(
            dict(
                id=i,
                key=key,
                title=title,
                severity=severity,
                cwe=cwe,
                log=log,
                origin="Demo" if body.case else "Upload · normalized to fixture",
                state="detected",
                target=target,
                audit=[],
                created=now(),
                category="Unknown" if not key else "Security" if cwe else "Functional",
                risk="Fixture-only tests. No live CVE feed or full repository coverage. Review deployment impact.",
            ),
            "Incident detected",
        )


@app.get("/api/incidents")
def listing():
    return dict(
        target=target,
        ai="Advisory model" if provider.endpoint else "Deterministic",
        scenarios={k: v[0] for k, v in cases.items()},
        items=[d for d in all_rows() if d["target"] == target],
    )


@app.get("/api/incidents/{i}")
def detail(i: int):
    return get(i)


@app.get("/api/incidents/{i}/report")
def report(i: int):
    return JSONResponse(
        get(i), headers={"Content-Disposition": f"attachment; filename=INC-{i}.json"}
    )


def worker(i, action):
    d = get(i)
    try:
        if action == "investigate":
            p = proposal(d["key"])
            d["analysis"] = {k: p[k] for k in ("path", "line", "source", "reason")}
            d["analysis"]["confidence"] = (
                "High for fixture"
                if d["origin"] == "Demo"
                else "Tentative fixture match"
            )
            try:
                d["advice"] = provider.explain(d, p)
            except Exception:
                d["advice"] = "Model unavailable"
            event = "Source correlated"
        elif action == "validate":
            d["runs"] = sandbox.validate(d["patch"])
            d.setdefault("history", []).append(d["runs"])
            d["state"] = (
                "awaiting_approval"
                if sandbox.passed(d["runs"])
                else "validation_failed"
            )
            event = "Docker validation completed"
        elif action == "pr":
            d["pr"] = git.publish(d)
            event = "Pull request created"
        elif action == "merge":
            git.merge(d["pr"])
            d["state"] = "merged"
            event = "Simulated merge" if not git.repo else "GitHub merge"
    except Exception:
        d["error"] = (
            "Validator unavailable or timed out. Check Docker and rebuild the image."
            if action == "validate"
            else "Operation failed. Check fixture, repository and remote state before retrying."
        )
        if action in ("validate", "investigate"):
            d["state"] = "validation_failed" if action == "validate" else "failed"
        event = d["error"]
    d.pop("busy", None)
    with lock:
        save(d, event)


@app.post("/api/incidents/{i}/{action}")
def advance(i: int, action: str, jobs: BackgroundTasks, request: Request):
    with lock:
        d = get(i)
        state = d["state"]
        if d.get("busy"):
            raise HTTPException(409, "Operation in progress")
        d.pop("error", None)
        if action == "investigate" and state in ("detected", "failed"):
            if not d["key"]:
                d.update(
                    state="failed",
                    error="No unique match. Submit one supported synthetic trace.",
                )
                return save(d, d["error"])
            d["state"] = "investigating"
        elif action == "patch" and state == "investigating" and d.get("analysis"):
            d.update(
                state="patch_proposed",
                patch=proposal(d["key"]),
                branch=f"sentinelfix/inc-{i}-{secrets.token_hex(4)}",
            )
            return save(d, "Patch and tests prepared")
        elif action == "validate" and state in ("patch_proposed", "validation_failed"):
            d.pop("runs", None)
            d["state"] = "validating"
        elif action in ("pr", "approve", "merge") and sandbox.passed(d.get("runs", {})):
            if (
                action == "approve"
                and state == "awaiting_approval"
                and d.get("pr")
                and request.headers.get("x-approve") == str(i)
            ):
                d.update(
                    state="approved",
                    approval=dict(
                        time=now(),
                        actor="Admin" if admin else "Local operator",
                        revision=d["pr"].get("sha", d["branch"]),
                    ),
                )
                return save(d, "Human approval recorded")
            if not (
                (action == "pr" and state == "awaiting_approval" and not d.get("pr"))
                or (
                    action == "merge"
                    and state == "approved"
                    and d.get("approval")
                    and d.get("pr")
                )
            ):
                raise HTTPException(409, "Review gate blocked")
        else:
            raise HTTPException(409, "Invalid transition or missing checks")
        d["busy"] = action
        jobs.add_task(worker, i, action)
        return save(d, action.capitalize() + " started")


rows = all_rows()
for row in rows:
    if row.pop("busy", None):
        row.update(
            state="failed",
            error="Interrupted. Check remote state and restart investigation.",
        )
        for field in ("approval", "pr", "runs", "analysis", "patch"):
            row.pop(field, None)
        save(row, row["error"])
if not rows and not git.repo:
    for key in reversed(cases):
        create(Input(case=key))
app.mount("/", StaticFiles(directory="web", html=True))
