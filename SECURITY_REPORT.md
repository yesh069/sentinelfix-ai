# Defensive assessment · 16 December 2026

## Release 2 update

Local Bandit review found 17 low, no medium and no high results across 14 modules, principally process-launch review items. Local Trivy OS and Python package inventories returned zero findings for the evaluated console and validator builds. The updated [hosted pipeline](https://github.com/yesh069/sentinelfix-ai/actions/runs/49754241445) gates both images. An older candidate Gitleaks image evaluated separately showed high and critical dependencies. It is excluded from the application. CI now verifies the checksum of the pinned Gitleaks release and scans Git history with it.

Both baseline and patched revisions now run detect-secrets without online verification in addition to the AST check. Scanner errors block progress. This does not establish that every credential can be detected. GitHub Actions inputs and artifacts may be visible in a public repository. Submit only non-sensitive examples. Groq receives fixed data and anonymized functional expressions. Model responses carry no shell or merge permissions.

## Historical v1 assessment

| Scope | Result |
|---|---|
| Bandit, nine application modules | 0 high, 0 medium, 14 low. Four B404 imports, eight B603 process calls and two B607 executable lookups. |
| Trivy validator image | Initial slim build had 58 OS and 5 Python high findings. Updated Alpine build retained one high, one medium and one low in pip vendor metadata. Removed pip after installation. Final local OS and Python scan returned zero findings. |
| pip-audit | No known vulnerabilities in the resolved requirements. [CycloneDX inventory](evidence/sbom.json) |
| npm audit | No known vulnerabilities reported in the browser test dependencies |
| Gitleaks | No matches in scanned Git history patches. CI repeats the scan with redaction. |
| Dynamic controls | Local API tests exercise role and confirmation boundaries, missing results, conflicting transitions, malformed input and provider output. No external targets were scanned. |

Low findings remain visible. The runner and bootstrap use fixed argument lists and no shell. Trust in PATH and Docker administration remains necessary. Use a managed execution environment and review executable resolution before broader deployment.

The five intentionally defective examples are separate from application SAST. They remain baseline source for repeatable remediation. The application never serves them as a public service. The offline runner checks service imports against the Python standard library, performs limited literal matching and runs Bandit on the service. CI checks the platform dependencies separately. There is no live vulnerability feed inside the runner.

Review themes include OWASP access control, API resource limits, ASVS input validation, LLM output handling and excessive agency. This is not a compliance assessment. No active ZAP campaign, penetration test, production identity review or independent certification was performed. Scans describe specific builds and cannot guarantee absence of defects. See [residual risks](THREAT_MODEL.md).
