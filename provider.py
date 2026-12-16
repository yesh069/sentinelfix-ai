import os
import httpx

endpoint = os.getenv("AI_URL", "")
model = os.getenv("AI_MODEL", "")


def explain(d, p):
    if not endpoint:
        return ""
    if not endpoint.startswith("https://"):
        raise ValueError()
    # No raw uploads, repository content or generated commands cross this boundary.
    response = httpx.post(
        endpoint,
        headers={"Authorization": "Bearer " + os.environ["AI_KEY"]},
        json={
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": "Suggest a review consideration in one sentence for this synthetic incident: "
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
    return response.json()["choices"][0]["message"]["content"][:500]
