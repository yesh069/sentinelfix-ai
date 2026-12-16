# SentinelFix AI

[![Verify](https://github.com/yesh069/sentinelfix-ai/actions/workflows/verify.yml/badge.svg)](https://github.com/yesh069/sentinelfix-ai/actions/workflows/verify.yml)
[Runnable release](https://github.com/yesh069/sentinelfix-ai/releases/latest) · [Codex evidence pack](CODEX_EVIDENCE.md) · [Demo guide](DEMO_GUIDE.md) · [Test report](TEST_REPORT.md)

A product search fails when a customer enters **Chef's tea**. How can a reviewer know that a proposed change fixes the incident and keeps ordinary searches working? SentinelFix links the incident to a source line, runs the same two tests against both revisions in separate offline containers, and records the evidence behind each approval.

![Investigation with source evidence](evidence/console.png)

## Run the demo

Install Python 3.12–3.14 with venv and Docker Desktop or Docker Engine with Compose v2 and Linux containers. Start Docker. Extract the release ZIP and run this from its root. The first build needs internet access.

```sh
python start.py
```

Open [the console](http://127.0.0.1:8765). Select **Unsafe product search query** → **Investigate** → **Generate patch** → **Validate in Docker**. Inspect baseline and patched checks, then create the simulated PR, approve and simulate merge. Download the [JSON report](evidence/sample-report.json). Ctrl+C stops the server.

No credentials are required. The default investigation uses deterministic templates and Python AST analysis. The five bundled Python examples are synthetic. Only the PR and merge are simulated in this mode. The browser never executes the fixture service. An optional model supplies a constrained review recommendation. GitHub mode requires a separate authorized fixture repository with protected main and CI. See [deployment and configuration](DEPLOYMENT.md).

## Verify

Use an activated virtual environment in the project root. Browser checks require Chrome, Node 22.12+ and a running local demo.

```sh
python -m pip install -r requirements-dev.txt
docker compose build
python -m pytest --cov
npm ci --ignore-scripts
npm test
python tests/benchmark.py
```

![Baseline and patched validation](evidence/results.png)

## Engineering notes

[Architecture](ARCHITECTURE.md) · [API](API.md) · [Threat model](THREAT_MODEL.md) · [Security controls](SECURITY.md) · [Assessment](SECURITY_REPORT.md) · [Test plan](TEST_PLAN.md) · [Progress](PROGRESS.md) · [Changes](CHANGELOG.md) · [Contributor rules](AGENTS.md)

Use this as a single-operator evaluation build. It does not diagnose arbitrary repositories or accept arbitrary executable patches. Do not expose the console to the public internet.
