import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import time
import uuid
from collections import deque
from contextlib import closing
from pathlib import Path

from fastapi.responses import JSONResponse

import hosted

window: deque[float] = deque()
stats: dict[str, float] = {"requests": 0, "errors": 0, "elapsed_ms": 0}


def migrate(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version > 1:
            raise RuntimeError("Database is newer than this build")
        if version == 0:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY,payload TEXT NOT NULL CHECK(json_valid(payload)))"
            )
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS creation_key ON incidents(json_extract(payload,'$.request_key'),json_extract(payload,'$.target'))"
            )
            conn.execute("PRAGMA user_version=1")


def readiness(db):
    try:
        with closing(
            sqlite3.connect(f"file:{Path(db).as_posix()}?mode=ro", uri=True)
        ) as c:
            c.execute("SELECT id FROM incidents LIMIT 1")
        if hosted.enabled():
            try:
                if hosted.api("actions/workflows/validate.yml")["state"] == "active":
                    return {"ready": True, "provider": "GitHub Actions"}
            except Exception:
                pass
            return JSONResponse({"ready": False}, 503)
        docker = shutil.which("docker")
        if docker:
            subprocess.run(
                [docker, "image", "inspect", "sentinelfix-validator:local"],
                check=True,
                timeout=4,
                capture_output=True,
            )
            return {"ready": True}
    except (sqlite3.Error, OSError, subprocess.SubprocessError):
        pass
    return JSONResponse({"ready": False}, 503)


def authorize(request, admin):
    headers = request.headers
    intake = request.url.path == "/api/intake" and request.method == "POST"
    if not intake and headers.get("x-console") != "1":
        return 403
    if request.method == "POST":
        t = time.monotonic()
        while window and window[0] < t - 60:
            window.popleft()
        if len(window) >= 120:
            return 429
        window.append(t)
        if (
            not headers.get("content-length", "").isdigit()
            or int(headers["content-length"]) > 65536
        ):
            return 413
    if intake:
        return 0
    if admin:
        auth = headers.get("authorization", "").encode()
        viewer = os.getenv("VIEWER_KEY", "")
        file = os.getenv("OPERATORS_FILE", "")
        if file and auth.startswith(b"Bearer "):
            try:
                records = json.loads(Path(file).read_text(encoding="utf8"))
                entry = records.get(hashlib.sha256(auth[7:]).hexdigest())
                if (
                    entry
                    and entry["expires"] > time.time()
                    and re.fullmatch("[a-zA-Z0-9_-]{1,40}", entry["name"])
                ):
                    request.state.operator = entry["name"]
                    role = entry["role"]
                    if role in ("operator", "viewer", "reviewer"):
                        if request.method == "GET":
                            return 0
                        review = request.url.path.endswith(("/approve", "/merge"))
                        return (
                            0 if role == ("reviewer" if review else "operator") else 403
                        )
            except Exception:
                return 403
        if not secrets.compare_digest(auth, ("Bearer " + admin).encode()):
            if len(viewer) < 32 or not secrets.compare_digest(
                auth, ("Bearer " + viewer).encode()
            ):
                return 401
            if request.method != "GET":
                return 403
    return 0


async def monitor(request, call_next, admin):
    start = time.monotonic()
    rid = uuid.uuid4().hex
    code = authorize(request, admin) if request.url.path.startswith("/api/") else 0
    if code:
        return JSONResponse(
            {
                "detail": {
                    401: "Admin or viewer key required",
                    403: "Forbidden",
                    413: "Request too large",
                    429: "Try again in one minute",
                }[code]
            },
            code,
        )
    try:
        response = await call_next(request)
    except sqlite3.Error:
        response = JSONResponse({"detail": "Storage unavailable"}, 503)
    elapsed = round((time.monotonic() - start) * 1000, 2)
    stats["requests"] += 1
    stats["errors"] += int(response.status_code >= 400)
    stats["elapsed_ms"] += elapsed
    response.headers["X-Request-ID"] = rid
    response.headers["X-Content-Type-Options"] = "nosniff"
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            dict(
                id=rid,
                ms=elapsed,
                status=response.status_code,
                incident=request.path_params.get("i"),
            )
        )
    )
    return response
