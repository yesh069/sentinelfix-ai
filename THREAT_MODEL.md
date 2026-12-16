# STRIDE review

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
