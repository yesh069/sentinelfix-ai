# Verification results · 16 December 2026

| Check | Observed result |
|---|---|
| Windows, Python 3.14.6, Docker Desktop | 30 pytest cases passed, one Starlette TestClient deprecation warning in 13.26 seconds |
| GitHub Actions Ubuntu, Python 3.13 | [30 passed, one warning, 97% coverage](https://github.com/yesh069/sentinelfix-ai/actions/runs/49749809639) |
| Local Python statement coverage | 408 of 420 statements, rounded to 97%. API 97%, operations 99%, repository 98%, policy and sandbox 100% |
| Chrome via Playwright | Five simulated incident-to-merge journeys passed, including report assertions. Repeated from a clean source archive. |
| axe | No violations returned for the selected WCAG tags on the investigation views at 1340, 768 and 390 pixels after contrast fixes |
| Clean bootstrap | Extracted Git archive, ran python start.py, installed dependencies, built image, initialized schema and served console on loopback |
| Read benchmark | 60 list requests, 4 workers, 10 incidents. Median 22.4 ms and p95 31.5 ms on the Windows development host |
| Static checks | Ruff format, lint, mypy with untyped body checks and node --check passed |
| Failure paths | Missing and failing checks, sandbox timeout, concurrent reservation, provider schema failures, changed GitHub head, missing CI, failed merge response, bad credentials and role violations covered |

The coverage figure covers the nine production Python modules in .coveragerc. It does not measure JavaScript, fixture line coverage or branch coverage. Bootstrap and runner unit tests intercept subprocess calls to inspect the protocol. Separate Docker tests run real commands. The CI coverage artifact is available on the linked run.

The API test suite also checks migration rejection, backup integrity, rollback, key deduplication, input limits and read filtering. TestClient warns about its HTTP client transition. Track migration before upgrading Starlette. No test was skipped to achieve these counts.

The measurements do not establish a production SLA. Sustained load, memory, CPU, queue depth, live provider latency, manual assistive technology, Lighthouse, Firefox and Safari remain unmeasured. Hosted application PR creation and approval were contract-tested only. An operator must authorize and review a live target before a real merge.
