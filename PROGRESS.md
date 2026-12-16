# Release plan

## Release 2 status

[Current checklist](CHECKLIST.md) · [Evidence](CODEX_EVIDENCE.md) · [Hosted verification](https://github.com/yesh069/sentinelfix-ai/actions/runs/49754241445)

Groq, remote validation, PR creation and a human-approved merge have now been exercised with synthetic data. PR #2 is intentionally open. The remainder of this document records the original v1 plan.

The named SentinelFix_AI.md was absent at inspection. The supplied implementation brief and later QA requirements define this release. Preserve the existing single-host console and restrict repair scope to the bundled examples.

1. Baseline complete. Eleven local tests and first GitHub Actions run passed. First Chrome walkthrough uncovered a modal race, fixed before publication.
2. Extend cases and gate logic. Require five failing baselines, five passing repairs, complete scanner records, changed-head rejection and approval.
3. Exercise operations. Add bounded inputs, operator roles, migrations, recovery, health, risk evidence, model contracts and three viewport tests.
4. Verify release. Measure backend coverage (target 85%, critical modules 95%), read latency (local p95 under 250 ms at four clients), security and reproducible packaging. Keep failed checks blocking.
5. Publish reports, architecture, residual risks and a runnable release. Remote production deployment is out of scope. Real merges require operator approval.

Main risks are untrusted inputs, shared host Docker access, fixture drift, incomplete scans and interrupted remote writes. Keep controls outside the model and review twice before tagging.

## Release checkpoint

Implemented and verified locally and on hosted CI: five synthetic cases, bounded ingestion, isolated validation, risk and approval gates, simulated PRs, reporting, telemetry, migrations, role checks and browser journeys. The clean archive test passed. See TEST_REPORT.md and SECURITY_REPORT.md.

Partially verified: the GitHub and model integrations use contract tests. No live model call or application-originated remote merge was performed. The scope stays limited to known fixtures. No arbitrary repository repair, OAuth, webhooks, public deployment or multi-tenant support is claimed.

Next work: verify protected test-repository behavior with a designated human reviewer, move jobs to stronger isolated workers, add individual identity and tamper-resistant audit storage, then run extended load and accessibility evaluations.
