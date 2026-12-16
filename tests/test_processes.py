import io
import json
import subprocess
import sys
from types import SimpleNamespace


def test_runner_protocol(monkeypatch, tmp_path, capsys):
    payload = dict(
        path="fixtures/cart.py",
        testpath="fixtures/test_cart.py",
        code="import os",
        tests="",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    commands = []

    def capture(args, **kwargs):
        commands.append(args)
        return SimpleNamespace(
            returncode=0,
            stdout='{"results":{}}' if args[0] == "detect-secrets" else "test protocol",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", capture)
    __import__("runner")
    assert len(commands) == 3
    assert json.loads(capsys.readouterr().out)["Dependencies"]["ok"]


def test_bootstrap(monkeypatch):
    commands = []

    def capture(args, **kwargs):
        assert kwargs["check"]
        commands.append(args)

    monkeypatch.setattr(subprocess, "run", capture)
    __import__("start")
    assert commands[-2] == ["docker", "compose", "build"]
    assert "127.0.0.1" in commands[-1]
