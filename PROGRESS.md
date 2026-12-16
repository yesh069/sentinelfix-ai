# Release plan

The named SentinelFix_AI.md was absent at inspection. The supplied implementation brief and later QA requirements define this release. Preserve the existing single-host console and restrict repair scope to the bundled examples.

1. Baseline complete. Eleven local tests and first GitHub Actions run passed. First Chrome walkthrough uncovered a modal race, fixed before publication.
2. Extend cases and gate logic. Require five failing baselines, five passing repairs, complete scanner records, changed-head rejection and approval.
3. Exercise operations. Add bounded inputs, operator roles, migrations, recovery, health, risk evidence, model contracts and three viewport tests.
4. Verify release. Measure backend coverage (target 85%, critical modules 95%), read latency (local p95 under 250 ms at four clients), security and reproducible packaging. Keep failed checks blocking.
5. Publish reports, architecture, residual risks and a runnable release. Remote production deployment is out of scope. Real merges require operator approval.

Main risks are untrusted inputs, shared host Docker access, fixture drift, incomplete scans and interrupted remote writes. Keep controls outside the model and review twice before tagging.
