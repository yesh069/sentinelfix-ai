import base64
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from types import SimpleNamespace

import pytest
from test_api import app, client, url


def test_health_and_validation(monkeypatch):
    assert client.get("/health").is_success
    assert client.get("/api/ready").is_success
    assert client.get("/api/metrics").json()["requests"] > 0
    assert client.get(url, headers={"x-console": "0"}).status_code == 403
    assert client.post(url, json={}).status_code == 422
    assert client.post(url, json={"case": "invalid"}).status_code == 422
    assert client.post(url, json={"log": "a" * 33000}).status_code == 422
    assert client.post(url, json={"log": "a" * 66000}).status_code == 413
    assert client.get(url + " /123".strip()).status_code == 404
    assert client.get(url + "?limit=0").status_code == 422
    assert len(client.get(url + "?q=cart&limit=1").json()["items"]) == 1
    monkeypatch.setattr(app, "db", "missing-dir/db")
    assert client.get(url).status_code == 503
    assert client.get("/api/ready").status_code == 503


def test_viewer(monkeypatch):
    monkeypatch.setattr(app, "admin", "admin")
    monkeypatch.setenv("VIEWER_KEY", "v" * 32)
    h = {"Authorization": "Bearer " + "v" * 32}
    assert client.get(url, headers=h).is_success
    assert client.post(url, json={"case": "config"}, headers=h).status_code == 403


def test_limit(monkeypatch):
    import time
    from collections import deque

    monkeypatch.setattr(app.operations, "window", deque([time.monotonic()] * 120))
    assert client.post(url, json={"case": "cart"}).status_code == 429


def test_idempotence():
    h = {"Idempotency-Key": "unique"}

    def create(_):
        return client.post(url, json={"case": "config"}, headers=h).json()["id"]

    with ThreadPoolExecutor(4) as pool:
        ids = set(pool.map(create, range(4)))
    assert len(ids) == 1
    assert client.post(url, json={"case": "cart"}, headers=h).status_code == 409
    path = f"{url}/{ids.pop()}"
    assert client.get(path).json()["category"] == "Misconfiguration"
    with ThreadPoolExecutor(2) as pool:
        assert sorted(
            pool.map(lambda _: client.post(path + "/investigate").status_code, range(2))
        ) == [200, 409]


def test_backup(tmp_path):
    backup = tmp_path / "copy.db"
    with closing(sqlite3.connect(app.db)) as c, closing(sqlite3.connect(backup)) as b:
        c.backup(b)
        assert b.execute("pragma integrity_check").fetchone()[0] == "ok"
        assert (
            c.execute("select * from incidents").fetchall()
            == b.execute("select * from incidents").fetchall()
        )
        b.execute("begin")
        b.execute("delete from incidents")
        b.rollback()
        assert b.execute("select count(*) from incidents").fetchone()[0] > 0
        b.execute("pragma user_version=2")
    with pytest.raises(RuntimeError):
        app.operations.migrate(backup)


@pytest.mark.parametrize("response", ["malformed", "wrong location", "valid", "extra"])
def test_provider(monkeypatch, response):
    m = app.provider
    monkeypatch.setattr(m, "endpoint", "https://example.invalid")
    monkeypatch.setenv("AI_KEY", "test")

    def send(*args, **kwargs):
        assert "discard this" not in str(kwargs["json"])
        obj = dict(
            evidence="fixtures/cart.py:2", focus="compatibility", decision="review"
        )
        if response == "extra":
            obj["command"] = "invalid"
        if response == "wrong location":
            obj["evidence"] = "unknown"
        text = "{" if response == "malformed" else json.dumps(obj)
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"choices": [{"message": {"content": text}}]},
        )

    monkeypatch.setattr(m.httpx, "post", send)
    i = client.post(url, json={"log": "cart.py discard this"}).json()["id"]
    path = f"{url}/{i}"
    client.post(path + "/investigate")
    result = client.get(path).json()
    assert result["state"] == "investigating"
    assert (result["advice"] == "Model unavailable") == (response != "valid")


@pytest.mark.parametrize("failure", ["none", "drift", "missing", "refused", "exists"])
def test_github_contract(monkeypatch, failure):
    m = app.git
    monkeypatch.setattr(m, "repo", "example/demo")
    p = app.proposal("cart")
    d = dict(
        patch=p,
        title="Cart",
        log="Cart",
        risk="Review",
        branch="proposal",
        cwe="",
        runs={"before": {}},
        hosted_url="https://github.com/example/demo/actions/runs/1",
        inference=[dict(stage="repair", model="test", status="mock")],
    )
    calls = []

    def send(method, endpoint, **kw):
        calls.append((method, endpoint))
        result = {
            "branches/main": {"commit": {"sha": "base"}, "protected": True},
            "git/trees/base?recursive=1": {
                "tree": [dict(path=p["path"], mode="100644", sha="file")],
                "truncated": False,
                "sha": "tree",
            },
            "git/blobs/file": {"content": base64.b64encode(p["before"].encode())},
            "git/trees": {"sha": "new"},
            "git/commits": {"sha": "head"},
            "git/refs": {},
            "pulls": {
                "number": 1,
                "html_url": "https://github.com/example/demo/pull/1",
            },
            "pulls/1": {
                "head": {"sha": "head"},
                "base": {"sha": "base", "ref": "main"},
                "mergeable_state": "clean",
            },
            "commits/head/check-runs?per_page=100": {
                "total_count": 1,
                "check_runs": [{"conclusion": "success"}],
            },
            "pulls/1/merge": {"merged": True},
        }[endpoint.split("/demo/")[1]]
        if failure == "drift" and "content" in result:
            result["content"] = b""
        if failure == "missing" and "check_runs" in result:
            result["check_runs"] = []
        if failure == "refused" and "merged" in result:
            result["merged"] = False
        if failure == "exists" and "truncated" in result:
            result["truncated"] = True
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: result)

    monkeypatch.setattr(m.httpx, "request", send)
    if failure != "none":
        with pytest.raises(ValueError):
            m.merge(m.publish(d))
        return
    pr = m.publish(d)
    m.merge(pr)
    assert calls[-1][0] == "PUT"


def test_malformed():
    assert not app.sandbox.passed(None)


def test_timeout_cleanup(monkeypatch):
    s = app.sandbox
    calls = []

    def run(args, **kw):
        calls.append(args)
        if args[1] == "run":
            raise s.subprocess.TimeoutExpired("docker", 55)

    monkeypatch.setattr(s.subprocess, "run", run)
    with pytest.raises(s.subprocess.TimeoutExpired):
        s.validate(app.proposal("cart"))
    assert calls[-1][1] == "rm"
