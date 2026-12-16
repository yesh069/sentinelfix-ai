import json
import subprocess
import uuid

checks = {"Credential scan", "Tests", "Bandit", "Secrets", "Dependencies"}


def validate(p):
    results = {}
    for stage in ("before", "after"):
        name = "sf-" + uuid.uuid4().hex
        args = [
            "docker",
            "run",
            "--rm",
            "-i",
            "--name",
            name,
            "--pull=never",
            "--network=none",
            "--read-only",
            "--user=65534",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=384m",
            "--cpus=1",
            "--pids-limit=64",
            "--tmpfs=/tmp:size=32m,noexec,nosuid,nodev",
            "sentinelfix-validator:local",
        ]
        data = dict(
            code=p[stage], tests=p["tests"], path=p["path"], testpath=p["testpath"]
        )
        try:
            result = subprocess.run(
                args,
                input=json.dumps(data),
                capture_output=True,
                text=True,
                timeout=55,
                check=True,
            )
        except subprocess.TimeoutExpired:
            subprocess.run(
                ["docker", "rm", "-f", name], capture_output=True, timeout=10
            )
            raise
        results[stage] = json.loads(result.stdout)
    return results


def passed(r):
    try:
        return _complete(r)
    except (TypeError, KeyError, AttributeError):
        return False


def retryable(r):
    """Only a completed regression failure can trigger an alternate repair."""
    try:
        return (
            all(set(r[s]) == checks for s in ("before", "after"))
            and all(
                r[s][k]["ok"] is True
                for s in ("before", "after")
                for k in checks - {"Tests"}
            )
            and all(
                r[s]["Tests"].get("status") == 1
                and "test_regression" in r[s]["Tests"]["output"]
                and "1 failed, 1 passed" in r[s]["Tests"]["output"]
                for s in ("before", "after")
            )
        )
    except (KeyError, TypeError, AttributeError):
        return False


def _complete(r):
    return (
        all(set(r.get(s, {})) == checks for s in ("before", "after"))
        and r["before"]["Bandit"].get("status") in (0, 1)
        and r["before"]["Tests"].get("status") == 1
        and all(r["after"][k].get("status") == 0 for k in ("Tests", "Bandit"))
        and all(r[s]["Credential scan"]["status"] == 0 for s in ("before", "after"))
        and r["before"]["Dependencies"].get("ok") is True
        and "1 failed, 1 passed" in r["before"]["Tests"]["output"]
        and "2 passed" in r["after"]["Tests"]["output"]
        and "test_regression" in r["before"]["Tests"]["output"]
        and not r["before"]["Tests"]["ok"]
        and all(
            isinstance(c["output"], str) and c["command"] and type(c["ok"]) is bool
            for s in ("before", "after")
            for c in r[s].values()
        )
        and all(c["ok"] is True for c in r["after"].values())
    )
