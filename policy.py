import hashlib
import json

from cases import proposal
from sandbox import passed


def digest(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()


def assess(d):
    if not passed(d["runs"]):
        return "Blocked. Validation incomplete or failed."
    high = (
        d["key"] in ("orders", "billing")
        or d["origin"] != "Demo"
        or d.get("advice", "").startswith("Escalate")
    )
    level = "High" if high else "Moderate" if d["cwe"] else "Low"
    return (
        f"{level} review risk. One service line changed. Two tests passed after a reproduced failure. "
        + (
            "Owner review required for access, credentials or uncertain evidence. "
            if high
            else ""
        )
        + "Fixture scope only. No offline CVE feed. "
        + d["patch"]["reason"]
    )


def ready(d):
    return (
        passed(d.get("runs", {}))
        and d.get("validated") == digest(d["patch"])
        and d["patch"] == proposal(d["key"])
        and d.get("risk") == assess(d)
    )
