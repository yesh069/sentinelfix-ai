# Defensive assessment · 16 December 2026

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
