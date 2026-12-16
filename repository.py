import base64
import os
import re

import httpx
from dotenv import load_dotenv

load_dotenv()
repo = os.getenv("GITHUB_REPO", "")
token = os.getenv("GITHUB_TOKEN", "")
branch = os.getenv("GITHUB_BASE", "main")
if not re.fullmatch("[a-zA-Z0-9_-]{1,80}", branch):
    raise ValueError("Invalid base branch")
if repo and not re.fullmatch(r"[\w-]+/[\w.-]+", repo):
    raise ValueError("Invalid repository")


def github(method, path, **body):
    response = httpx.request(
        method,
        f"https://api.github.com/repos/{repo}/{path}",
        headers={"Authorization": f"Bearer {token}"},
        json=body or None,
        timeout=15,
        trust_env=False,
    )
    response.raise_for_status()
    return response.json()


def publish(d):
    if not repo:
        return dict(label=f"Simulated PR #{d['id']}")
    p = d["patch"]
    base = github("GET", "branches/" + branch)["commit"]["sha"]
    tree = github("GET", f"git/trees/{base}?recursive=1")
    files = {f["path"]: f for f in tree["tree"]}
    original = files[p["path"]]
    if tree["truncated"] or original["mode"] != "100644" or p["testpath"] in files:
        raise ValueError()
    raw = github("GET", "git/blobs/" + original["sha"])
    if base64.b64decode(raw["content"]).decode() != p["before"]:
        raise ValueError()
    changes = [
        dict(path=path, mode="100644", type="blob", content=content)
        for path, content in [(p["path"], p["after"]), (p["testpath"], p["tests"])]
    ]
    new = github("POST", "git/trees", base_tree=tree["sha"], tree=changes)
    sha = github(
        "POST", "git/commits", message=d["title"], tree=new["sha"], parents=[base]
    )["sha"]
    github("POST", "git/refs", ref="refs/heads/" + d["branch"], sha=sha)
    body = f"{d['log']} • {d['cwe']}\n{p['reason']}\n\n```diff\n{p['diff']}```\n{d['risk']}\n"
    if d.get("hosted_url"):
        body += f"\n[Hosted before/after run]({d['hosted_url']})\n"
    for item in d.get("inference", []):
        body += f"\n- {item['stage']}: {item['model']} ({item['status']})"
    for stage, checks in d["runs"].items():
        body += f"\n### {stage}\n" + "".join(
            f"- {k}: {'passed' if v['ok'] else 'failed'}\n" for k, v in checks.items()
        )
    pr = github(
        "POST", "pulls", title=d["title"], body=body, head=d["branch"], base=branch
    )
    return dict(
        label=f"GitHub #{pr['number']}",
        url=pr["html_url"],
        number=pr["number"],
        sha=sha,
        base=base,
        base_ref=branch,
    )


def merge(pr):
    if not repo:
        return
    path = f"pulls/{pr['number']}"
    live = github("GET", path)
    if (
        live["head"]["sha"] != pr["sha"]
        or live["base"]["sha"] != pr["base"]
        or live["base"]["ref"] != branch
        or live["mergeable_state"] != "clean"
        or not github("GET", "branches/" + branch)["protected"]
    ):
        raise ValueError()
    checks = github("GET", f"commits/{pr['sha']}/check-runs?per_page=100")
    runs = checks["check_runs"]
    if (
        not runs
        or len(runs) != checks["total_count"]
        or any(run["conclusion"] != "success" for run in runs)
    ):
        raise ValueError("Required CI evidence unavailable")
    if not github("PUT", path + "/merge", sha=pr["sha"])["merged"]:
        raise ValueError()
