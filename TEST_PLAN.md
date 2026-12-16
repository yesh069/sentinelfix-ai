# Verification strategy

For v2 run node tests/studio.cjs after npm test. Validate the signed delivery contract, role expiry, interrupted jobs, model format failures, alternative guards and artifact rejection paths. Use a disposable authorized base branch for any real PR with a designated human reviewer.

Run the commands in README on a disposable database with Docker online. Never run the browser suite against connected mode. A fresh demo contains all five cases.

| Layer | Required observation |
|---|---|
| API | Invalid input rejected without echo. Authorization, duplicate keys, conflict handling and limits enforced. |
| Persistence | Concurrent transitions reserve once. Backup matches the source. Newer schema rejected. |
| Model | Invalid JSON, invented locations and extra fields degrade safely. No raw upload context. |
| GitHub | Contract tests cover exact source, stale head, truncated tree, absent checks and rejected merge. |
| Runner | For each case one test fails and one passes before. Both pass after. Missing checks and timeouts block review. |
| Browser | Create, investigate, propose, validate, review, approve, merge and download five reports. Test search, filters, dialogs and Escape. |
| Accessibility | axe WCAG rule selection at 1340, 768 and 390 pixels. Inspect contrast and overflow. |
| CI | Ruff, mypy, syntax, coverage, npm audit, Bandit, pip-audit, Gitleaks and Trivy must succeed. |
| Performance | Read-only benchmark of 60 requests with four clients. Target local p95 under 250 ms with ten rows. |

For staging add independent identity checks, an authorized remote PR exercise, recovery during live jobs, slower hardware, manual screen-reader testing, Firefox and Safari, larger datasets and sustained load. Keep remote tests separate from deterministic CI.
