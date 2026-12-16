import hashlib
import hmac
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

import functional
import groq_client
import hosted
import integrations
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
target = f"{git.repo}@{git.branch}" if git.repo else "Local simulation"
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


allowed_hosts = ["localhost", "127.0.0.1", "testserver"]
if render_host := os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    if len(admin) < 32 or "*" in render_host:
        raise RuntimeError("Render requires an exact hostname and a strong ADMIN_KEY")
    allowed_hosts.append(render_host)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)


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
    entry = dict(time=now(), event=event, state=d["state"])
    key = os.getenv("AUDIT_KEY", "")
    if len(key) >= 32:
        entry["seal"] = audit_seal(d, entry, d["audit"], key)
    d["audit"].append(entry)
    with closing(sqlite3.connect(db)) as c:
        c.execute(
            "INSERT OR REPLACE INTO incidents VALUES(?,?)", (d["id"], json.dumps(d))
        )
        c.commit()
    return d


def audit_seal(d, entry, prior, key):
    payload = [
        d["target"],
        d["id"],
        prior[-1].get("seal", "") if prior else "",
        {k: v for k, v in entry.items() if k != "seal"},
    ]
    return hmac.digest(
        key.encode(), json.dumps(payload, sort_keys=True).encode(), "sha256"
    ).hex()


def audit_status(d):
    key = os.getenv("AUDIT_KEY", "")
    if len(key) < 32:
        return "unsigned"
    for idx, event in enumerate(d["audit"]):
        if event.get("seal") != audit_seal(d, event, d["audit"][:idx], key):
            return "unverified"
    return "verified"


def get(i):
    for d in all_rows():
        if d["id"] == i and d["target"] == target:
            return d
    raise HTTPException(404, "Incident not found")


class Input(BaseModel):
    source: str = Field(default="", max_length=1000)
    path: str = Field(default="", max_length=65)
    zero_on_boundary: bool = False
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
    f = None
    try:
        if body.case in functional.EXAMPLES:
            f = functional.example(body.case)
        elif body.path or body.source:
            if not body.zero_on_boundary or body.case:
                raise ValueError()
            f = functional.parse(body.path, body.source, body.log)
    except (ValueError, SyntaxError, RecursionError):
        raise HTTPException(
            422,
            "Use a supported function with a matching line 2 traceback and confirm the zero result.",
        )
    with lock:
        matches = [
            k
            for k, v in cases.items()
            if v[3].split()[0].lower() in body.log.lower()
            or k + ".py" in body.log.lower()
        ]
        key = body.case or (matches[0] if len(matches) == 1 else "")
        if f:
            key = body.case or "custom"
        if key and not f and key not in cases:
            raise HTTPException(422, "Invalid scenario")
        title, severity, cwe, log = (
            cases[key][:4]
            if key and not f
            else ("Unrecognized incident", "Unknown", "", "No unique fixture match")
        )
        if f:
            title, severity, cwe, log = (
                f"Boundary failure in {f['name']}",
                "Medium",
                "",
                f"{functional.SIGNALS[f['shape']]} {f['path']}:2",
            )
        rows = all_rows()
        if request_key:
            for previous in rows:
                if (
                    previous["target"] == target
                    and previous.get("request_key") == request_key
                ):
                    if previous["key"] != key or previous.get("function") != f:
                        raise HTTPException(409, "Duplicate request key")
                    return previous
        i = rows[0]["id"] + 1 if rows else 101
        return save(
            dict(
                id=i,
                request_key=request_key,
                key=key,
                function=f,
                title=title,
                severity=severity,
                cwe=cwe,
                log=log,
                origin="Demo"
                if body.case
                else "Source and traceback"
                if f
                else "Upload · normalized to fixture",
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
        validator="GitHub Actions" if hosted.enabled() else "Docker",
        ai="Groq"
        if groq_client.active()
        else "Advisory model"
        if provider.endpoint
        else "Deterministic",
        scenarios={
            "conversion": "Conversion rate · division by zero",
            "recent": "Latest reading · empty list",
            **{k: v[0] for k, v in cases.items()},
        },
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


@app.post("/api/intake")
async def ingest(request: Request):
    raw = await request.body()
    key = integrations.signed_event(raw, request.headers)
    try:
        body = Input.model_validate_json(raw)
    except ValueError:
        raise HTTPException(422, "Malformed event")
    if not body.log or body.source or body.path or body.case:
        raise HTTPException(422, "Send a log only")
    row = create(body, key)
    return {"id": row["id"], "state": row["state"]}


@app.get("/api/workspace")
def inventory(path: str = ""):
    try:
        return integrations.source(path) if path else integrations.inventory()
    except Exception:
        raise HTTPException(422, "Unsupported module or repository unavailable")


@app.get("/api/incidents/{i}/status")
def status(i: int):
    d = get(i)
    try:
        return dict(
            audit=audit_status(d), remote=integrations.remote_status(d.get("pr", {}))
        )
    except Exception:
        raise HTTPException(503, "GitHub status unavailable")


def worker(i, action, *, continuing=False):
    d = get(i)
    try:
        if action == "investigate" and d.get("function"):
            d["analysis"] = functional.investigate(d)
            event = "Trace and function verified"
        elif action == "patch":
            d["plan"] = functional.plan(d)
            d.update(
                state="patch_proposed",
                patch=policy.expected(d),
                branch=f"sentinelfix/inc-{i}-{secrets.token_hex(4)}",
            )
            event = "Repair selected and tests compiled"
        elif action == "investigate":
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
                d["advice"] = (
                    groq_client.review(d, p)
                    if groq_client.active()
                    else provider.explain(d, p)
                )
            except Exception:
                d["advice"] = "Model unavailable"
            event = "Source correlated"
        elif action == "validate":
            if d["patch"] != policy.expected(d):
                raise ValueError()

            def progress(link):
                with lock:
                    d["hosted_url"] = link
                    save(d, "Hosted job started")

            d["validator"] = "GitHub Actions" if hosted.enabled() else "Docker"
            for attempt in range(2):
                d["runs"] = (
                    hosted.validate(d, progress)
                    if hosted.enabled()
                    else sandbox.validate(d["patch"])
                )
                d.setdefault("history", []).append(d["runs"])
                if attempt or not d.get("function") or not sandbox.retryable(d["runs"]):
                    break
                previous = d["patch"]
                d.setdefault("rejected", []).append(previous)
                d["plan"] = functional.plan(d)
                d["patch"] = policy.expected(d)
                if d["patch"]["tests"] != previous["tests"]:
                    raise ValueError()
                d.pop("hosted_url", None)
                d.pop("runs")
                with lock:
                    save(
                        d,
                        "Regression failed. Trying one alternate guard with unchanged tests",
                    )
            d["validated"] = policy.digest(d["patch"])
            d["risk"] = policy.assess(d)
            d["state"] = (
                "awaiting_approval"
                if sandbox.passed(d["runs"])
                else "validation_failed"
            )
            event = d["validator"] + " validation completed"
            d["comparison"] = {
                k: {"baseline": v["ok"], "patched": d["runs"]["after"][k]["ok"]}
                for k, v in d["runs"]["before"].items()
                if k in d["runs"]["after"]
            }
        elif action == "pr":
            d["pr"] = git.publish(d)
            event = "Pull request created"
        elif action == "merge":
            git.merge(d["pr"])
            d["state"] = "merged"
            event = "Simulated merge" if not git.repo else "GitHub merge"
    except Exception:
        d["error"] = (
            (
                "Hosted validation failed. Check workflow and repository access."
                if hosted.enabled()
                else "Validator unavailable or timed out. Check Docker and rebuild the image."
            )
            if action == "validate"
            else "Operation failed. Check fixture, repository and remote state before retrying."
        )
        if action in ("validate", "investigate", "patch"):
            d["state"] = "validation_failed" if action == "validate" else "failed"
        event = d["error"]
    # Polling clients must not see an idle row between automatic stages.
    if continuing and not d.get("error"):
        d["busy"] = "autofix"
    else:
        d.pop("busy", None)
    with lock:
        save(d, event)


def autofix(i):
    worker(i, "investigate", continuing=True)
    for action in ("patch", "validate"):
        with lock:
            row = get(i)
            if row.get("busy") != "autofix" or row.get("error"):
                return
            if action == "patch" and not row.get("function"):
                if row["state"] != "investigating":
                    return
                row.update(
                    patch=policy.expected(row),
                    branch=f"sentinelfix/inc-{i}-{secrets.token_hex(4)}",
                    state="patch_proposed",
                )
                save(row, "Patch and tests prepared")
                continue
            if (
                action == "patch"
                and row["state"] != "investigating"
                or action == "validate"
                and row["state"] != "patch_proposed"
            ):
                return
            if action == "validate":
                row["state"] = "validating"
            row["busy"] = action
            save(row, action.capitalize() + " started")
        worker(i, action, continuing=action == "patch")


@app.post("/api/incidents/{i}/{action}")
def advance(i: int, action: str, jobs: BackgroundTasks, request: Request):
    with lock:
        d = get(i)
        state = d["state"]
        if d.get("busy"):
            raise HTTPException(409, "Operation in progress")
        d.pop("error", None)
        if action == "autofix" and state == "detected" and d["key"]:
            d.update(busy="investigate", state="investigating")
            jobs.add_task(autofix, i)
            return save(d, "Automatic investigation started")
        if action == "investigate" and state in ("detected", "failed"):
            if not d["key"]:
                d.update(
                    state="failed",
                    error="No unique match. Submit one supported synthetic trace.",
                )
                return save(d, d["error"])
            d["state"] = "investigating"
        elif (
            action == "reject"
            and state in ("patch_proposed", "validation_failed", "awaiting_approval")
            and not d.get("pr")
        ):
            d.setdefault("rejected", []).append(d.pop("patch"))
            for field in ("runs", "validated", "hosted_url", "branch", "risk"):
                d.pop(field, None)
            d["state"] = "investigating"
            d.pop("comparison", None)
            return save(d, "Proposal rejected. Validation cleared.")
        elif (
            action == "patch"
            and state == "investigating"
            and d.get("analysis")
            and d.get("function")
        ):
            pass
        elif action == "patch" and state == "investigating" and d.get("analysis"):
            d.update(
                state="patch_proposed",
                patch=proposal(d["key"]),
                branch=f"sentinelfix/inc-{i}-{secrets.token_hex(4)}",
            )
            return save(d, "Patch and tests prepared")
        elif action == "validate" and state in ("patch_proposed", "validation_failed"):
            d.pop("runs", None)
            d.pop("hosted_url", None)
            d["state"] = "validating"
        elif (
            action in ("pr", "approve", "merge")
            and audit_status(d) != "unverified"
            and policy.ready(d)
        ):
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
                        actor=getattr(
                            request.state,
                            "operator",
                            "Admin" if admin else "Local operator",
                        ),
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


def recover(row):
    action = row.pop("busy", None)
    if not action or row["target"] != target:
        return
    if action == "validate":
        row.update(
            state="validation_failed",
            error="Validation interrupted. Retry with the same proposal.",
        )
    elif action in ("pr", "merge"):
        row.update(
            state="reconcile",
            error="Remote operation interrupted. Check GitHub before any further action.",
        )
    else:
        row.update(state="failed", error="Interrupted. Restart investigation.")
    save(row, row["error"])


operations.migrate(db)
rows = all_rows()
for row in rows:
    recover(row)
if not any(row["target"] == target for row in rows) and not git.repo:
    for key in [*reversed(cases), "conversion"]:
        create(Input(case=key, log=""), None)
app.mount("/", StaticFiles(directory="web", html=True))
