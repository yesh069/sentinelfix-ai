# STRIDE review

## Additional release 2 boundaries

The configured Actions repository and main branch are trusted code execution infrastructure. Repository owners and workflow maintainers can affect results. A random ticket, expected workflow head and patch digest address accidental cross-run substitution. They cannot attest a compromised worker. Only dispatch non-sensitive functional examples. Artifact storage receives no GitHub Authorization header. The console never passes user-supplied shell commands to the runner.

Signed event intake checks freshness and delivery ID. Optional audit seals detect edits to individual events, but do not prevent rollback, deletion or corruption of unrelated metadata. Keep keys outside the database. Treat operator files as sensitive and revoke entries when no longer needed.

Scope covers the operator workstation, SQLite evidence, GitHub authority, sandbox, provider and browser. Actors include the authorized reviewer, a read-only viewer, an untrusted uploader, a compromised upstream dependency and a local process with host access.

```mermaid
flowchart TB
  subgraph Untrusted
    Input[Text evidence]
    Model[Provider reply]
    Remote[Remote fixture]
  end
  subgraph Host
    UI[Browser]
    API[API and policy]
    DB[(Audit database)]
    Engine[Docker CLI]
  end
  Input --> UI --> API
  Model -->|schema and location| API
  Remote -->|exact comparison| API
  API --> DB
  API --> Engine
  Engine -->|no mounts or network| Disposable[Non-root disposable runner]
  API -->|reviewed revision only| GitHub[Protected main]
```

| Threat | Likelihood / impact | Control | Residual risk |
|---|---|---|---|
| Spoofed reviewer | Medium / high | Bearer key in connected mode, role checks, separate confirmation | Shared admin credential cannot prove individual identity |
| Tampered patch | Medium / high | Recompute proposal and digest, verify head and base, fail on missing checks | Workstation and Docker daemon remain trusted |
| Repudiated approval | Medium / high | Timestamped actor, revision and action in same transaction | Host administrator could modify SQLite |
| Information disclosure | Medium / high | Discard raw logs, bounded provider fields, local-only UI, no container credentials | Reports contain synthetic source and repository metadata |
| Resource exhaustion | Medium / medium | Request limits, timeouts, CPU, PID and memory caps | Aggregate concurrency and database growth need operational controls |
| Privilege escalation | Low / critical | No model tools, fixed fixture paths, non-root runner, no mounts, dropped capabilities, no network | Containers share a kernel. Never run hostile code here |

Priority controls cover mutation authorization, missing evidence, revision drift and untrusted model output. The API tests exercise these boundaries. Remote branch policy, host security, credential theft and concurrent remote mutations require separate operator controls. Re-evaluate before adding webhooks, arbitrary repositories or multiple tenants.
