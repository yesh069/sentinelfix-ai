# SentinelFix v2 verification checklist

Checked items have evidence at the stated scope. Open items remain outside this verified release.

## Incident to merged fix

- [x] Public GitHub repository, commit history, AGENTS.md, Codex evidence, runnable source release and demo recording.
- [x] Five original synthetic incidents plus conversion and latest-reading examples. Text import and signed intake with duplicate suppression.
- [x] Correlate an unfamiliar two-line function and traceback across four expression families. [Hosted example](evidence/hosted-function.json)
- [x] Groq diagnosis, constrained model selection of a replacement and test inputs, AST verification, generated assertions and deterministic fallback. Report model IDs, timing, token counts and retries.
- [x] Automatic investigation through validation. Try one alternate guard on eligible regression failures with unchanged tests. Reject and regenerate before creating a PR.
- [x] Local Docker and online GitHub Actions validation. Verify ticket, head, patch digest, scanner completeness and approval revision.
- [x] Real PRs, branch protection and CI checks. [Approved merge](https://github.com/yesh069/sentinelfix-ai/pull/1) and [open judges' review](https://github.com/yesh069/sentinelfix-ai/pull/2).
- [x] JSON, printable PDF, split diff, timeline, exact incident matching, trends, repeat runs, dark mode, repository browser and remote status lookup.

## Operations and verification

- [x] Expiring and revocable named operator, reviewer and viewer keys. Optional chained audit seals, signed intake and SQLite backup utility.
- [x] Interrupted remote operations stop for reconciliation. Interrupted validation permits deliberate retry.
- [x] Credential and static checks on revisions, dependency allowlist, Git history scans, platform dependency audit, SBOM and container scans.
- [x] Local or hosted dispatch with no Docker required on the console machine in hosted mode. Separate non-root API container smoke-tested.
- [x] API, process, browser, failure, coverage, responsive layout and selected accessibility checks. [Test report](TEST_REPORT.md)

## Partial scope and outstanding work

- [ ] General multi-file repair, arbitrary repository test discovery and semantic retrieval. The release supports specific numeric functions and synthetic templates.
- [ ] OAuth, SSO, per-user sessions, multi-tenant isolation and simultaneous repository administration. An operator configures one authorized target and base per instance.
- [ ] Model billing, free-form agents, native monitoring connectors, GitHub webhook subscriptions, push notifications and automatic synchronization of externally merged PRs. Status lookup is on demand.
- [ ] Full dependency CVE analysis for uploaded projects, credential rotation integrations, comprehensive OWASP assessment, independent penetration testing, stronger worker isolation and externally immutable audit storage.
- [ ] Distributed durable queue, scheduled backups, continuous deployment and rollback, hosted dashboards and public HTTPS hosting.
- [ ] Extended load testing, browser matrix beyond Chrome, screen-reader and Lighthouse evaluation, JavaScript coverage, visual regression baselines and a separate slide presentation.

The optional enhancements above are distinct from the competition submission artifacts. No production certification or competition score is claimed.

