# SentinelFix AI

[Explore the public console](https://sentinelfix-ai-yesh069.onrender.com/) | [Illustrated walkthrough (PDF)](web/guide.pdf)

[![Verify](https://github.com/yesh069/sentinelfix-ai/actions/workflows/verify.yml/badge.svg)](https://github.com/yesh069/sentinelfix-ai/actions/workflows/verify.yml)
[Runnable release and video](https://github.com/yesh069/sentinelfix-ai/releases/latest) · [Codex evidence](CODEX_EVIDENCE.md) · [Checklist](CHECKLIST.md) · [Test report](TEST_REPORT.md)

A conversion report crashes on days with zero visits. SentinelFix connects a traceback to the return statement, selects a repair with Groq, reproduces the failure and tests the change on a separate revision. A human decides whether to merge.

**See the real workflow.** [PR #1](https://github.com/yesh069/sentinelfix-ai/pull/1) merged into the protected review-lab branch after human approval. [PR #2](https://github.com/yesh069/sentinelfix-ai/pull/2) stays open for judges. Both use synthetic examples. The default console simulates GitHub writes.

![Split review and Groq execution](evidence/split.png)

## Quick start

Use Python 3.12–3.14 with venv. Extract the [latest release](https://github.com/yesh069/sentinelfix-ai/releases/latest) and open its project folder. Choose a validator.

- **Local** — Start Docker with Linux containers and Compose v2. No credentials are required.
- **Online** — Use an authorized GitHub copy of this release on main with Actions enabled. Set VALIDATOR=github, VALIDATOR_REPO and VALIDATOR_TOKEN in .env as described in [Deployment](DEPLOYMENT.md). No Docker installation is needed on the console machine.

For live inference copy .env.example to .env and set GROQ_API_KEY privately. The app reports deterministic mode without credentials. Setup and online integrations need internet access.

```sh
python start.py
```

Open [the console](http://127.0.0.1:8765). Choose **New incident → Conversion rate → Run through validation**. Review the model decisions, diff and checks. Create a simulated PR, confirm approval and merge. Print or download JSON. [Demo guide](DEMO_GUIDE.md)

## Model scope

Groq selects a diagnosis, one of two permitted guards and numeric inputs. Python verifies the AST, generates assertions and applies the change. The model cannot execute commands. Supported inputs are standalone ratios, averages and first/last lookups with an explicit zero boundary contract. For the original five scenarios Groq advises on review and the application supplies repair templates. [Scope and remaining work](CHECKLIST.md)

## Verify

Use an activated virtual environment, Docker, Chrome and Node 22.12+. Run browser checks against a fresh local simulation on port 8765 only.

```sh
python -m pip install -r requirements-dev.txt
docker compose build
python -m pytest --cov
npm ci --ignore-scripts
npm test
node tests/studio.cjs
python tests/benchmark.py
```

![Baseline and patched checks](evidence/results.png)

[Architecture](ARCHITECTURE.md) · [API](API.md) · [Threat model](THREAT_MODEL.md) · [Security](SECURITY.md) · [Assessment](SECURITY_REPORT.md) · [Tests](TEST_PLAN.md) · [Progress](PROGRESS.md) · [Changelog](CHANGELOG.md) · [Contributor rules](AGENTS.md)

Use authorized synthetic data. Keep the evaluation build on loopback or behind a managed private gateway.
