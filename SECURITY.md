# Security policy

Use synthetic data only. Do not point SentinelFix at production repositories. Keep the single-process API on loopback. Do not run it as administrator. The local Docker daemon is trusted infrastructure. Use an isolated development machine.

For suspected exposure revoke and rotate the credential immediately, review access history and remove affected material from retained artifacts. A source change alone cannot revoke a secret.

Report concerns privately to the repository owner through GitHub private vulnerability reporting if enabled. Otherwise use a private maintainer contact. Do not post credentials, personal data or sensitive logs to public issues. Include affected version, observed impact and sanitized evidence.

[Threat model](THREAT_MODEL.md) · [Assessment](SECURITY_REPORT.md)
