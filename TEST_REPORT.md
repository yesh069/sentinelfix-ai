# Verification results · 16 December 2026

## Release 2 results

- Python 3.14.6 on Windows completed 54 tests in 27.08 seconds with one TestClient deprecation warning. Local statement coverage was 858/892 (96%) across 14 application modules. Policy, runner, sandbox and functional compilation were at 100%. App and hosted dispatch rounded to 95%, repository to 96% and operations to 97%.
- [Hosted CI](https://github.com/yesh069/sentinelfix-ai/actions/runs/49754241445) passed lint, type checks, both image builds, the automated tests, Chrome, dependency and history checks, and container gates. The browser suite includes the five original journeys plus a repository-driven automatic run, rejection and alternate repair, revalidation, simulated approval, browser PDF output, dark theme, trends, repeat and custom import.
- Verified two live Groq and GitHub PR journeys, one approved merge on review-lab, one intentionally open PR, and a separate [hosted custom module](evidence/hosted-function.json). See CODEX_EVIDENCE.md for the fallback and stage measurements.
- The hosted API image returned HTTP 200 on /health with a read-only root filesystem and no Docker socket. A separate dispatcher test verified online readiness and a matching report artifact.
- Loopback list workload of 60 reads across four clients and nine incidents measured 9.6 ms median and 13.7 ms p95. Different row counts preclude a direct speedup claim.
- Accessibility checks used selected axe rules in Chrome. They cannot certify WCAG compliance. See CHECKLIST.md for unmeasured areas.

## Historical v1 baseline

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

The coverage figure covers the nine original Python modules. It does not measure JavaScript, fixture line coverage or branch coverage. Bootstrap and runner unit tests intercept subprocess calls to inspect the protocol. Separate Docker tests run real commands. The CI coverage artifact is available on the linked run.

The API test suite also checks migration rejection, backup integrity, rollback, key deduplication, input limits and read filtering. TestClient warns about its HTTP client transition. Track migration before upgrading Starlette. No test was skipped to achieve these counts.

The measurements do not establish a production SLA. Sustained load, memory, CPU, queue depth, live provider latency, manual assistive technology, Lighthouse, Firefox and Safari remain unmeasured. In v1, hosted application PR creation and approval were contract-tested only. An operator must authorize and review a live target before a real merge.
