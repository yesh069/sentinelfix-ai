"""Dispatch trusted validation jobs without giving the console a Docker socket."""

import io
import json
import os
import re
import time
import uuid
import zipfile

import httpx
from dotenv import load_dotenv

import policy

load_dotenv()


def enabled():
    return os.getenv("VALIDATOR", "docker") == "github"


def settings():
    repo = os.getenv("VALIDATOR_REPO", "")
    token = os.getenv("VALIDATOR_TOKEN", "") or os.getenv("GITHUB_TOKEN", "")
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo) or not token:
        raise ValueError("Hosted validator is not configured")
    return repo, token


def api(path, body=None):
    repo, token = settings()
    r = httpx.request(
        "POST" if body else "GET",
        f"https://api.github.com/repos/{repo}/{path}",
        headers={"Authorization": "Bearer " + token},
        json=body,
        trust_env=False,
        timeout=20,
    )
    if r.status_code == 302 and path.endswith("/zip"):
        location = r.headers["location"]
        if not location.startswith("https://"):
            raise ValueError()
        # Never forward the GitHub credential to artifact storage.
        r = httpx.get(location, timeout=25, trust_env=False)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
            if archive.getinfo("validation.json").file_size > 60000:
                raise ValueError()
            return json.loads(archive.read("validation.json"))
    r.raise_for_status()
    return r.json() if r.content else {}


def validate(d, progress):
    repo, _ = settings()
    ticket = uuid.uuid4().hex
    digest = policy.digest(d["patch"])
    dispatch = {"key": d["key"], "plan": d.get("plan"), "function": d.get("function")}
    workflow = "actions/workflows/validate.yml"
    head = api("commits/main")["sha"]
    api(
        workflow + "/dispatches",
        {
            "ref": "main",
            "inputs": {
                "ticket": ticket,
                "spec": json.dumps(dispatch),
                "digest": digest,
            },
        },
    )
    deadline = time.monotonic() + 360
    run = None
    while time.monotonic() < deadline:
        time.sleep(5)
        if not run:
            runs = api(
                workflow + "/runs?event=workflow_dispatch&branch=main&per_page=50"
            )["workflow_runs"]
            run = next(
                (
                    r
                    for r in runs
                    if r["display_title"] == "Validation " + ticket
                    and r["head_sha"] == head
                ),
                None,
            )
            if not run:
                continue
            progress(f"https://github.com/{repo}/actions/runs/{run['id']}")
        path = f"actions/runs/{run['id']}"
        status = api(path)
        if status["status"] != "completed":
            continue
        if status["conclusion"] != "success":
            raise ValueError("Hosted job failed")
        artifacts = api(path + "/artifacts")["artifacts"]
        item = next(a for a in artifacts if a["name"] == ticket and not a["expired"])
        result = api(f"actions/artifacts/{item['id']}/zip")
        if result["digest"] != digest or result["ticket"] != ticket:
            raise ValueError()
        return result["runs"]
    raise TimeoutError()


def job():
    import sandbox

    spec = json.loads(os.environ["SF_SPEC"])
    patch = policy.expected(spec)
    digest = policy.digest(patch)
    if digest != os.environ["SF_DIGEST"]:
        raise ValueError("Revision mismatch")
    result = dict(
        digest=digest, ticket=os.environ["SF_TICKET"], runs=sandbox.validate(patch)
    )
    with open("validation.json", "w", encoding="utf8") as out:
        json.dump(result, out)


if __name__ == "__main__":
    job()
