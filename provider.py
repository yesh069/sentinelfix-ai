import os
from typing import Literal

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict

load_dotenv()
endpoint = os.getenv("AI_URL", "")
model = os.getenv("AI_MODEL", "")


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    evidence: str
    focus: Literal["authorization", "data integrity", "configuration", "compatibility"]
    decision: Literal["review", "escalate"]


def explain(d, p):
    if not endpoint:
        return ""
    if not endpoint.startswith("https://"):
        raise ValueError()
    location = f"{p['path']}:{p['line']}"
    response = httpx.post(
        endpoint,
        headers={"Authorization": "Bearer " + os.environ["AI_KEY"]},
        json={
            "model": model,
            "max_tokens": 150,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "user",
                    "content": "Triage this synthetic failure. Return JSON matching "
                    + str(Review.model_json_schema())
                    + ". Copy this evidence location exactly: "
                    + location
                    + " "
                    + d["log"]
                    + " "
                    + p["reason"],
                }
            ],
        },
        timeout=15,
        trust_env=False,
    )
    response.raise_for_status()
    item = Review.model_validate_json(
        response.json()["choices"][0]["message"]["content"]
    )
    if item.evidence != location:
        raise ValueError()
    return f"{item.decision.title()} · {item.focus} · {location}"
