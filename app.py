import hashlib
import json
import os
import secrets
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

import operations
import policy
import provider
import repository as git
import sandbox
from cases import cases, proposal

load_dotenv()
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
    response = await operations.monitor(request, call_next, admin)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'"
    )
    response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.exception_handler(RequestValidationError)
async def bad_input(request, exc):
    return JSONResponse(
        {"detail": "Invalid input. Use a scenario or up to 32000 characters."}, 422
    )


@app.get("/health")
def health():
    return {"status": "online"}


@app.get("/api/ready")
def ready():
    return operations.readiness(db)


@app.get("/api/metrics")
def metrics():
    return dict(
        **operations.stats,
        busy=sum(bool(d.get("busy")) for d in all_rows() if d["target"] == target),
    )


def now():
    return datetime.now(timezone.utc).isoformat()


def all_rows():
    with closing(sqlite3.connect(db)) as c:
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
def create(
    body: Input, idempotency_key: str | None = Header(default=None, max_length=96)
):
    if not body.case and not body.log.strip() or body.case and body.log.strip():
        raise HTTPException(422, "Provide one scenario or log")
    request_key = (
        hashlib.sha256(idempotency_key.encode()).hexdigest()
        if isinstance(idempotency_key, str)
        else None
    )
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
        if request_key:
            for previous in rows:
                if (
                    previous["target"] == target
                    and previous.get("request_key") == request_key
                ):
                    if previous["key"] != key:
                        raise HTTPException(409, "Duplicate request key")
                    return previous
        i = rows[0]["id"] + 1 if rows else 101
        return save(
            dict(
                id=i,
                request_key=request_key,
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
                category="Misconfiguration"
                if key == "config"
                else "Unknown"
                if not key
                else "Security"
                if cwe
                else "Functional",
                risk="Fixture-only tests. No live CVE feed or full repository coverage. Review deployment impact.",
            ),
            "Incident detected",
        )


@app.get("/api/incidents")
def listing(
    q: str = "", offset: int = Query(0, ge=0), limit: int = Query(500, ge=1, le=500)
):
    rows = [
        d
        for d in all_rows()
        if d["target"] == target
        and q.lower() in (d["title"] + " " + d["key"] + " " + d["state"]).lower()
    ]
    return dict(
        target=target,
        ai="Advisory model" if provider.endpoint else "Deterministic",
        scenarios={k: v[0] for k, v in cases.items()},
        items=rows[offset : offset + limit],
        total=len(rows),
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
            d["analysis"] = {
                k: p[k] for k in ("path", "line", "source", "reason", "before")
            }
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
            d["validated"] = policy.digest(d["patch"])
            d["risk"] = policy.assess(d)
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
        elif action in ("pr", "approve", "merge") and policy.ready(d):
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
                    and d["approval"]["revision"] == d["pr"].get("sha", d["branch"])
                )
            ):
                raise HTTPException(409, "Review gate blocked")
        else:
            raise HTTPException(409, "Invalid transition or missing checks")
        d["busy"] = action
        jobs.add_task(worker, i, action)
        return save(d, action.capitalize() + " started")


operations.migrate(db)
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
        create(Input(case=key, log=""), None)
app.mount("/", StaticFiles(directory="web", html=True))
