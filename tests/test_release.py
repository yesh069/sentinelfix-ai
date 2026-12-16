import base64
import copy
import hashlib
import hmac
import io
import json
import time
import zipfile

import httpx
import pytest
from test_api import app, client, url

import maintenance

g = app.groq_client
h = app.hosted
f = app.functional


@pytest.mark.parametrize("key", ["conversion", "recent", "cart"])
def test_auto(key, monkeypatch):
    stages = []
    save = app.save

    def record_stage(row, event):
        stages.append((row["state"], row.get("busy")))
        return save(row, event)

    i = client.post(url, json={"case": key}).json()["id"]
    monkeypatch.setattr(app, "save", record_stage)
    path = f"{url}/{i}"
    assert client.post(path + "/autofix").is_success
    d = client.get(path).json()
    assert d["state"] == "awaiting_approval", d.get("error")
    assert all(busy for _, busy in stages[:-1]), stages
    assert stages[-1] == ("awaiting_approval", None)
    assert app.policy.ready(d)
    assert client.post(path + "/reject").is_success
    assert client.post(path + "/pr").status_code == 409
    assert client.post(path + "/patch").is_success
    next_patch = client.get(path).json()["patch"]
    assert next_patch["tests"] == d["patch"]["tests"]
    if d["function"]:
        assert next_patch["after"] != d["patch"]["after"]


@pytest.mark.parametrize(
    "expr", ["sum(values) / len(values)", "values[0]", "values[-1]"]
)
def test_custom(expr):
    payload = {
        "path": "prices.py",
        "source": "def amount(values):\n    return " + expr,
        "log": 'File "prices.py", line 2 '
        + ("IndexError" if "[" in expr else "ZeroDivisionError"),
        "zero_on_boundary": True,
    }
    d = client.post(url, json=payload).json()
    assert d["key"] == "custom"
    assert app.sandbox.passed(app.sandbox.validate(f.build(d["function"], f.plan(d))))
    for change in [
        {"log": "other.py:2"},
        {"source": "pass"},
        {"path": "../other.py"},
        {"zero_on_boundary": False},
        {"source": "def amount(values):\n    return 123"},
    ]:
        assert client.post(url, json={**payload, **change}).status_code == 422


def test_groq(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "testing-only")
    d = {"function": f.example("recent"), "log": "synthetic"}
    answers = iter(
        [
            400,
            {"cause": "empty sequence at last element", "boundary": "empty list"},
            {"replacement": f.options("last")[0]},
            {"first": "7", "second": "4", "boundary": "empty list"},
            {"focus": "authorization", "decision": "review"},
            {"unexpected": "value"},
            500,
            500,
        ]
    )

    def send(endpoint, **kw):
        item = next(answers)
        assert endpoint == g.URL
        assert kw["json"]["response_format"]["json_schema"]["strict"]
        return httpx.Response(
            item if type(item) is int else 200,
            request=httpx.Request("POST", endpoint),
            json={
                "choices": [{"message": {"content": json.dumps(item)}}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 2},
            },
        )

    monkeypatch.setattr(g.httpx, "post", send)
    p = f.investigate(d)
    assert "Groq" in p["confidence"]
    assert f.plan(d) == {"style": 0, "x": 7, "y": 4}
    assert g.review(d, p).startswith("Review")
    assert g.review(d, p).startswith("Groq unavailable")
    assert g.review(d, p).startswith("Groq unavailable")
    assert d["inference"][0]["attempts"] == 2
    assert "testing-only" not in json.dumps(d)


def test_identity(monkeypatch, tmp_path):
    monkeypatch.setattr(app, "admin", "test")
    key = "temporary"
    store = tmp_path / "roles.json"
    monkeypatch.setenv("OPERATORS_FILE", str(store))

    def setup(role, expires):
        store.write_text(
            json.dumps(
                {
                    hashlib.sha256(key.encode()).hexdigest(): dict(
                        role=role, name="Reviewer1", expires=expires
                    )
                }
            )
        )

    headers = {"Authorization": "Bearer " + key}
    setup("reviewer", time.time() + 300)
    assert client.get(url, headers=headers).is_success
    assert client.post(url, json={"case": "cart"}, headers=headers).status_code == 403
    setup("operator", time.time() + 300)
    assert client.post(url, json={"case": "cart"}, headers=headers).is_success
    assert client.post(url + "/101/merge", headers=headers).status_code == 403
    setup("operator", 0)
    assert client.get(url, headers=headers).status_code == 401


def test_intake(monkeypatch, tmp_path):
    monkeypatch.setenv("WEBHOOK_SECRET", "a" * 32)
    monkeypatch.setenv("AUDIT_KEY", "b" * 32)
    raw = b'{"log":"ZeroDivisionError cart.py:2"}'
    stamp = str(int(time.time()))
    sig = hmac.digest(b"a" * 32, (stamp + ".delivery1.").encode() + raw, "sha256").hex()
    headers = {"x-delivery": "delivery1", "x-timestamp": stamp, "x-signature": sig}

    def ingest():
        return client.post("/api/intake", headers=headers, content=raw)

    d = ingest().json()
    assert ingest().json() == d
    path = f"{url}/{d['id']}"
    assert client.get(path + "/status").json()["audit"] == "verified"
    row = client.get(path).json()
    row["audit"][0]["event"] = "different"
    assert app.audit_status(row) == "unverified"
    headers["x-signature"] = "invalid"
    assert ingest().status_code == 403
    headers["x-timestamp"] = "0"
    assert ingest().status_code == 400
    assert maintenance.snapshot(app.db, tmp_path).exists()


def test_repository(monkeypatch):
    path = "/api/workspace"
    paths = client.get(path).json()["files"]
    for name in paths:
        assert client.get(path, params={"path": name}).json()["source"]
    assert client.get(path, params={"path": "../notallowed"}).status_code == 422
    monkeypatch.setattr(app.git, "repo", "org/sample")

    def send(method, route):
        if route.startswith("branches/"):
            return {"commit": {"sha": "head"}, "protected": True}
        if route.startswith("git/"):
            return {
                "tree": [{"path": "amount.py", "size": 50, "mode": "100644"}],
                "truncated": False,
            }
        if route.startswith("contents/"):
            return {
                "content": base64.b64encode(
                    b"def amount(values):\n    return values[0]\n"
                )
            }
        return {
            "head": {"sha": "h"},
            "base": {"ref": "main", "sha": "b"},
            "state": "open",
            "merged": False,
        }

    monkeypatch.setattr(app.git, "github", send)
    assert (
        client.get(path + "?path=amount.py").json()["log"] == "IndexError amount.py:2"
    )
    assert app.integrations.remote_status(dict(number=1, sha="h", base="b"))["current"]


@pytest.mark.parametrize(
    "mode", ["ok", "failed", "tampered", "invalid_location", "oversize"]
)
def test_remote(monkeypatch, mode):
    monkeypatch.setenv("VALIDATOR", "github")
    monkeypatch.setenv("VALIDATOR_REPO", "org/demo")
    monkeypatch.setenv("VALIDATOR_TOKEN", "mock")
    monkeypatch.setattr(h.time, "sleep", lambda _: None)
    sent = {}

    def request(method, endpoint, **kw):
        payload = {}
        code = 200
        if endpoint.endswith("/dispatches"):
            sent.update(kw["json"]["inputs"])
        elif endpoint.endswith("/validate.yml"):
            payload = {"state": "active"}
        elif endpoint.endswith("/commits/main"):
            payload = {"sha": "head"}
        elif "runs?" in endpoint:
            payload = {
                "workflow_runs": [
                    {
                        "id": 77,
                        "display_title": "Validation " + sent["ticket"],
                        "head_sha": "head",
                    }
                ]
            }
        elif endpoint.endswith("/77"):
            payload = {
                "status": "completed",
                "conclusion": "failure" if mode == "failed" else "success",
            }
        elif endpoint.endswith("/artifacts"):
            payload = {
                "artifacts": [{"name": sent["ticket"], "expired": False, "id": 99}]
            }
        elif endpoint.endswith("/zip"):
            code = 302
        return httpx.Response(
            code,
            request=httpx.Request(method, endpoint),
            json=payload,
            headers={
                "location": "invalid"
                if mode == "invalid_location"
                else "https://storage.example.invalid/file"
            },
        )

    def download(endpoint, **kw):
        assert "headers" not in kw
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr(
                "validation.json",
                json.dumps(
                    {
                        "ticket": sent["ticket"],
                        "digest": sent["digest"] if mode == "ok" else "other",
                        "runs": {"sample": 1},
                    }
                ),
            )
        if mode == "oversize":
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("validation.json", "x" * 60001)
        return httpx.Response(
            200, request=httpx.Request("GET", endpoint), content=buf.getvalue()
        )

    monkeypatch.setattr(h.httpx, "request", request)
    monkeypatch.setattr(h.httpx, "get", download)
    assert app.operations.readiness(app.db)["ready"]
    d = dict(key="cart", patch=app.proposal("cart"))
    if mode == "ok":
        assert h.validate(d, lambda link: None) == {"sample": 1}
    else:
        with pytest.raises(ValueError):
            h.validate(d, lambda link: None)


def test_job(monkeypatch, tmp_path):
    p = app.proposal("cart")
    monkeypatch.setenv("SF_SPEC", json.dumps({"key": "cart"}))
    monkeypatch.setenv("SF_TICKET", "sample")
    monkeypatch.setenv("SF_DIGEST", app.policy.digest(p))
    monkeypatch.setattr(app.policy, "expected", lambda spec: p)
    monkeypatch.setattr(app.sandbox, "validate", lambda patch: {"unit": "protocol"})
    monkeypatch.chdir(tmp_path)
    h.job()
    assert json.loads((tmp_path / "validation.json").read_text())["ticket"] == "sample"
    monkeypatch.setenv("SF_DIGEST", "changed")
    with pytest.raises(ValueError):
        h.job()


@pytest.mark.parametrize(
    "action,expected",
    [
        ("merge", "reconcile"),
        ("pr", "reconcile"),
        ("validate", "validation_failed"),
        ("patch", "failed"),
    ],
)
def test_recovery(action, expected):
    d = client.post(url, json={"case": "cart"}).json()
    d["busy"] = action
    app.recover(d)
    assert app.get(d["id"])["state"] == expected


def test_refinement(monkeypatch):
    calls = []
    d = client.post(url, json={"case": "conversion"}).json()

    def validate(p):
        calls.append(p)
        sample = {
            k: dict(command="test", output="OK", ok=True, status=0)
            for k in app.sandbox.checks
        }
        base = copy.deepcopy(sample)
        base["Tests"].update(
            ok=False, status=1, output="test_regression 1 failed, 1 passed"
        )
        sample["Tests"]["output"] = "2 passed"
        return dict(before=base, after=base if len(calls) == 1 else sample)

    monkeypatch.setattr(app.sandbox, "validate", validate)
    path = f"{url}/{d['id']}"
    client.post(path + "/autofix")
    result = client.get(path).json()
    assert result["state"] == "awaiting_approval"
    assert len(calls) == 2 and calls[0]["after"] != calls[1]["after"]
    assert calls[0]["tests"] == calls[1]["tests"]
    assert not app.sandbox.retryable({})


def test_remote_failures(monkeypatch):
    monkeypatch.setenv("VALIDATOR", "github")
    monkeypatch.setenv("VALIDATOR_REPO", "")
    assert client.get("/api/ready").status_code == 503

    def fail(*args, **kwargs):
        raise RuntimeError()

    monkeypatch.setattr(app.integrations, "remote_status", fail)
    assert client.get(url + "/101/status").status_code == 503
    monkeypatch.setattr(h, "api", lambda *args: {"state": "disabled"})
    assert client.get("/api/ready").status_code == 503
    monkeypatch.setenv("WEBHOOK_SECRET", "")
    assert client.post("/api/intake", json={}).status_code == 404


def test_retry_schema(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")

    def fail(*a, **kw):
        raise httpx.ReadTimeout("offline")

    monkeypatch.setattr(g.httpx, "post", fail)
    d = {"function": f.example("recent")}
    assert f.plan(d) == dict(style=0, x=8, y=2)
    assert d["inference"][0]["attempts"] == 2
    monkeypatch.setattr(
        g,
        "choose",
        lambda *args: dict(
            cause="unknown", boundary="unknown", replacement=f.options("last")[0]
        ),
    )
    assert "deterministic" in f.investigate(d)["confidence"]
    assert f.plan(d)["x"] == 8


def test_invalid_source():
    for name, source in [
        ("class.py", "pass"),
        ("x.py", "def x(a):\n    return a[0]  # comment"),
        ("x.py", "def sum(n):\n    return n[0]"),
    ]:
        with pytest.raises(ValueError):
            f.parse(name, source, "IndexError x.py:2")
    module = f.example("recent")
    with pytest.raises(ValueError):
        f.build(module, dict(x=0, y=1, style=0))
    with pytest.raises(ValueError):
        f.build(dict(module, expr="other"), dict(x=1, y=1, style=0))
