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

## Explore SentinelFix AI

[Open the public console](https://sentinelfix-ai-yesh069.onrender.com/) to follow an incident from a Python error to human review. The tour shows four recorded cases and requires no login. It is read-only. If the free server is waking up, allow about a minute for the first load.

Follow the numbered markers in each screenshot. On mobile, scroll below the inbox to see the selected incident.

### 1. Investigate the failure

1. Select **INC-101** in the inbox. To filter by status, click **Awaiting approval** or **Merged records**. Click the same card again to reset the list.
2. Open **Investigation** and expand a Groq stage. Scroll to the root cause to see why reading the last item of an empty list raised an `IndexError`.
3. Select **Patch** to inspect the proposed fix.

![Markers for INC-101, Investigation and Patch](evidence/tour-1.png)

### 2. Compare the code

1. In **Patch**, compare **Before** and **After**. The revised function returns zero for an empty list and still returns the last item for a nonempty list. Scroll down to see the test changes.
2. Select **Validation** to see whether the tests reproduced the failure and passed after the fix.

![Markers for the Patch and Validation tabs above the code comparison](evidence/tour-2.png)

### 3. Verify the test results

1. In **Validation**, compare the baseline and patched results for each check.
2. Expand **Tests** under **Baseline** to read the failure. Repeat under **Patched** to see the passing run. Use **Open hosted job** to inspect the [GitHub Actions run](https://github.com/yesh069/sentinelfix-ai/actions/runs/49752928613).
3. Select **Pull request** to follow the change into review.

![Markers for Validation, the expandable Tests row and Pull request](evidence/tour-3.png)

### 4. Follow the human review

1. Read the risk assessment under **Pull request**. INC-101 was awaiting approval when recorded.
2. Follow **GitHub #2** to [check the current review status](https://github.com/yesh069/sentinelfix-ai/pull/2). For a completed merge, select **INC-102** and open [PR #1](https://github.com/yesh069/sentinelfix-ai/pull/1), which merged into `review-lab`. INC-103 shows a simulated merge.
3. Open **Audit** for the event timeline. Use **JSON** or **Print / PDF** at the bottom of the incident to save its report.

![Markers for Pull request, the GitHub PR link and Audit](evidence/tour-4.png)

[Download the illustrated walkthrough (PDF)](web/guide.pdf)
