import importlib
import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

folder = tempfile.TemporaryDirectory()
os.environ.update(
    GROQ_API_KEY="",
    GITHUB_BASE="main",
    AUDIT_KEY="",
    WEBHOOK_SECRET="",
    OPERATORS_FILE="",
    VIEWER_KEY="",
    VALIDATOR="docker",
    SF_DB=str(Path(folder.name) / "test.db"),
    GITHUB_REPO="",
    AI_URL="",
    ADMIN_KEY="",
)
app = importlib.import_module("app")

client = TestClient(app.app, headers={"x-console": "1"})
url = "/api/incidents"


def test_minimization():
    raw = "DatabaseError catalog.py:2 arbitrary-private-string"
    response = client.post(url, json={"log": raw})
    assert response.json()["key"] == "catalog"
    assert "private-string" not in Path(app.db).read_bytes().decode(errors="ignore")
    unknown = client.post(url, json={"log": "unrecognized"}).json()
    assert client.post(f"{url}/{unknown['id']}/investigate").json()["state"] == "failed"


def test_auth(monkeypatch):
    monkeypatch.setattr(app, "admin", "example")
    assert client.post(url, json={"case": "cart"}).status_code == 401
    assert (
        client.get(url, headers={"Authorization": "Bearer example"}).status_code == 200
    )


def test_lifecycle():
    i = client.post(url, json={"case": "catalog"}).json()["id"]
    path = f"{url}/{i}/"
    for action in ["merge", "approve", "validate", "pr"]:
        assert client.post(path + action).status_code == 409
    for action in ["investigate", "patch", "validate", "pr"]:
        assert client.post(path + action).is_success
    assert client.post(path + "merge").status_code == 409
    assert client.post(path + "approve").status_code == 409
    assert client.post(path + "approve", headers={"x-approve": str(i)}).is_success
    assert client.post(path + "merge").is_success
    assert client.get(path + "report").json()["state"] == "merged"
    assert client.post(path + "merge").status_code == 409


@pytest.mark.parametrize("failure", ["timeout", "missing", "failed"])
def test_fail_closed(monkeypatch, failure):
    def invalid(p):
        if failure == "timeout":
            raise TimeoutError()
        result = {
            s: {k: dict(ok=True, output="") for k in app.sandbox.checks}
            for s in ["before", "after"]
        }
        result["before"]["Tests"] = dict(ok=False, output="test_regression")
        if failure == "missing":
            del result["after"]["Bandit"]
        else:
            result["after"]["Tests"]["ok"] = False
        return result

    monkeypatch.setattr(app.sandbox, "validate", invalid)
    i = client.post(url, json={"case": "cart"}).json()["id"]
    path = f"{url}/{i}/"
    for action in ["investigate", "patch", "validate"]:
        assert client.post(path + action).is_success
    assert client.get(path + "report").json()["state"] == "validation_failed"
    for action in ["pr", "approve", "merge"]:
        assert (
            client.post(path + action, headers={"x-approve": str(i)}).status_code == 409
        )


def test_changed_remote_head(monkeypatch):
    monkeypatch.setattr(app.git, "repo", "example/demo")

    def mock(method, path):
        assert method == "GET"
        return {"head": {"sha": "changed"}}

    monkeypatch.setattr(app.git, "github", mock)
    with pytest.raises(ValueError):
        app.git.merge(dict(number=1, sha="approved"))
