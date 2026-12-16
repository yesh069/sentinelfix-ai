import base64
import hashlib
import hmac
import os
import re
import time
from pathlib import Path

from fastapi import HTTPException

import functional
import repository as git
from cases import cases


def inventory():
    paths = [f"fixtures/{key}.py" for key in cases] + list(functional.EXAMPLES.values())
    if not git.repo:
        return dict(files=paths, branch="local", protected=False)
    base = git.github("GET", "branches/" + git.branch)
    head = base["commit"]["sha"]
    tree = git.github("GET", f"git/trees/{head}?recursive=1")
    if tree["truncated"]:
        raise ValueError()
    files = [
        entry["path"]
        for entry in tree["tree"]
        if entry["mode"] == "100644"
        and entry.get("size", 1001) <= 1000
        and re.fullmatch(
            r"(?:[a-z][a-z0-9_]{0,29}/)?[a-z][a-z0-9_]{0,29}\.py", entry["path"]
        )
    ]
    return dict(
        files=files[:100], branch=git.branch, protected=base["protected"], head=head
    )


def source(path):
    index = inventory()
    if path not in index["files"]:
        raise ValueError()
    if git.repo:
        data = git.github("GET", f"contents/{path}?ref={index['head']}")
        code = base64.b64decode(data["content"]).decode("utf8")
    else:
        code = Path(path).read_text(encoding="utf8")
    for key in cases:
        if path == f"fixtures/{key}.py" and code == Path(path).read_text(
            encoding="utf8"
        ):
            return dict(path=path, source=code, case=key, log=cases[key][3])
    for signal in ("ZeroDivisionError", "IndexError"):
        log = f"{signal} {path}:2"
        try:
            f = functional.parse(path, code, log)
            return dict(path=path, source=f["before"], log=log)
        except ValueError:
            continue
    raise ValueError()


def signed_event(raw, headers):
    secret = os.getenv("WEBHOOK_SECRET", "")
    if len(secret) < 32:
        raise HTTPException(404, "Intake disabled")
    stamp = headers.get("x-timestamp", "")
    key = headers.get("x-delivery", "")
    if (
        not re.fullmatch("[0-9]{10}", stamp)
        or abs(time.time() - int(stamp)) > 300
        or not re.fullmatch("[a-zA-Z0-9_-]{8,64}", key)
    ):
        raise HTTPException(400, "Invalid delivery")
    digest = hmac.new(
        secret.encode(),
        stamp.encode() + b"." + key.encode() + b"." + raw,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(
        headers.get("x-signature", "").encode(), digest.encode()
    ):
        raise HTTPException(403, "Invalid signature")
    return "hook-" + key


def remote_status(pr):
    if not git.repo or not pr.get("number"):
        return {"state": "simulated"}
    item = git.github("GET", f"pulls/{pr['number']}")
    current = item["head"]["sha"] == pr["sha"] and item["base"]["ref"] == git.branch
    return dict(
        state="merged" if item["merged"] else item["state"],
        current=current,
        checks=item.get("mergeable_state", "unknown"),
        base_unchanged=item["base"]["sha"] == pr["base"],
    )
