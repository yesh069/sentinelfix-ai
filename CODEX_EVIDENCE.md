# Codex evidence pack

## Release 2 · Live execution evidence

| Incident | Model and validation evidence | Outcome |
|---|---|---|
| Conversion rate | [App report](evidence/live-review.json) · [Hosted run](https://github.com/yesh069/sentinelfix-ai/actions/runs/49752338219) | [PR #1](https://github.com/yesh069/sentinelfix-ai/pull/1) merged into protected review-lab with human authorization |
| Latest reading | [App report](evidence/judges-review.json) · [Hosted run](https://github.com/yesh069/sentinelfix-ai/actions/runs/49752928613) | [PR #2](https://github.com/yesh069/sentinelfix-ai/pull/2) open for judges |
| New unit-price module | [App report](evidence/hosted-function.json) · [Hosted run](https://github.com/yesh069/sentinelfix-ai/actions/runs/49754295346) | Passed validation, no remote mutation requested |

Codex implemented, ran and verified the integration from the authorized workspace. Runtime Groq calls used openai/gpt-oss-20b for diagnosis and test selection and openai/gpt-oss-120b for the repair choice. Each requested low reasoning effort and a 1,000-token completion cap. [Groq structured output documentation](https://console.groq.com/docs/structured-outputs) describes the supported schema mode. Model outputs are bounded choices. The app computes assertions and compiles guards deterministically.

The first live PR used deterministic test inputs after a Groq HTTP 400. It retained the failure record. The second live PR recorded 976 tokens across three successful stages. The hosted unit-price exercise used 1,022 tokens with measured stage latencies of 559, 398 and 646 ms. No hidden reasoning or secret values are included. The two PRs predate the additional detect-secrets check, which the later hosted exercise includes.

[Expanded CI](https://github.com/yesh069/sentinelfix-ai/actions/runs/49754241445) · [Split review capture](evidence/split.png) · [Checklist](CHECKLIST.md)

## Original release record

[Commit history](https://github.com/yesh069/sentinelfix-ai/commits/main/) · [First CI](https://github.com/yesh069/sentinelfix-ai/actions/runs/49748350037) · [Expanded CI](https://github.com/yesh069/sentinelfix-ai/actions/runs/49749809639) · [Contributor instructions](AGENTS.md)

## Model and effort record

The implementation session used OpenAI Codex based on GPT-6. The client did not expose a verified per-stage reasoning-effort setting, token count, cost, or model switches. No additional agents were used. Effort below describes observable work, not hidden model reasoning or invented configuration. The initial v1 runtime demo used no paid model calls. The optional provider contract was tested with controlled responses.

| Stage | Codex work and scope decision | Evidence |
|---|---|---|
| Discovery | Inspected empty directory and confirmed Docker, Python and Node. Chose a single local service for repeatable judging. | [Plan](PROGRESS.md), [architecture](ARCHITECTURE.md) |
| Investigation | Built a finite case catalog and line checks. Kept raw log input out of provider prompts. | [Catalog commit](https://github.com/yesh069/sentinelfix-ai/commit/025368a), [cases](cases.py) |
| Repair and validation | Reused test templates on both revisions and spent execution time on real Docker runs instead of model predictions. | [Runner commit](https://github.com/yesh069/sentinelfix-ai/commit/8839595), [downloaded report](evidence/sample-report.json) |
| Workflow | Added persistent transitions, optional GitHub adapter, review gate and interactive console. | [API commit](https://github.com/yesh069/sentinelfix-ai/commit/d5cacdc), [UI commit](https://github.com/yesh069/sentinelfix-ai/commit/7c811d9) |
| Review pass 1 | Browser timing and contrast checks exposed issues. Waited for refresh before closing creation and darkened text. Added browser assertions and a second clean installation run. | [Browser suite](tests/browser.cjs), [investigation capture](evidence/console.png) |
| Review pass 2 | Rechecked the validation boundary and image dependencies. Added digest binding, check-run verification, malformed-provider tests, and a smaller runtime without pip. | [Hardening](https://github.com/yesh069/sentinelfix-ai/commit/f6add33), [controls](tests/test_controls.py), [security report](SECURITY_REPORT.md) |
| Delivery | Used Git, GitHub CLI and Actions to publish traceable changes and independent hosted verification. | [QA commit](https://github.com/yesh069/sentinelfix-ai/commit/405f70b), [test report](TEST_REPORT.md) |

## Reproduction

Use [the walkthrough](DEMO_GUIDE.md). Compare the timestamps, validation commands, branch and approval in the exported report against the [results capture](evidence/results.png). Download the verification artifact from the hosted run for coverage XML and the dependency inventory. These records demonstrate a local simulated PR lifecycle. Publishing this repository through GitHub CLI is separate from the application's GitHub integration.
