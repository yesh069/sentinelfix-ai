import subprocess
import json
import uuid

checks = {"Tests", "Bandit", "Secrets", "Dependencies"}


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
    return (
        all(set(r.get(s, {})) == checks for s in ("before", "after"))
        and "test_regression" in r["before"]["Tests"]["output"]
        and not r["before"]["Tests"]["ok"]
        and all(c["ok"] is True for c in r["after"].values())
    )
