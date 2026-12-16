# Architecture

```mermaid
flowchart LR
  UI[Browser] -->|same origin| API[FastAPI state machine]
  API <--> DB[(SQLite)]
  API --> Cases[Cases and AST]
  Cases --> Model[Optional JSON review]
  Cases --> Patch[Template and regression]
  Patch --> Before[Offline baseline]
  Patch --> After[Offline repair]
  Before --> Policy[Evidence and risk]
  After --> Policy
  Policy --> PR[Simulation or GitHub PR]
  PR --> Operator[Human review]
  Operator --> Gate[Revision and CI checks]
  Gate --> Report[Merge and report]
```

- web serves static HTML, CSS and JavaScript. Polling follows active operations. The operator can inspect evidence, tests, diffs, history and a downloadable resolution record.
- app.py accepts bounded evidence, discards raw text and resolves a unique synthetic signal. Unmatched or ambiguous requests stop for human triage. cases.py locates a function return with Python AST and checks its line against the fixture log. A proposed branch is a local record until GitHub publication.
- provider.py accepts a constrained JSON decision with a matching source location. A failure retains deterministic evidence. policy.py raises review risk for uncertain matches, authorization, credentials or escalation. The score is a qualitative rule, not a probability.
- sandbox.py invokes a fixed Docker command twice. runner.py reports pytest, Bandit and AST checks. The same generated test file is applied to each revision. Validation and publication are separate operations.
- repository.py compares the remote blob to the tested baseline, creates a tree, commit, ref and PR, then verifies base, head, branch protection and successful check runs before a SHA-bound merge.
- operations.py owns admission, metrics, readiness and migration. A single process serializes transition reservations. Each row contains one JSON aggregate including timestamps, evidence, runs and approval, so each save commits the state and audit together. Worker completion is asynchronous. Interrupted jobs are marked failed on restart. Reconcile any remote writes before retrying.

```mermaid
stateDiagram-v2
  [*] --> detected
  detected --> investigating
  investigating --> patch_proposed
  investigating --> failed
  failed --> investigating
  patch_proposed --> validating
  validating --> validation_failed
  validation_failed --> validating
  validating --> awaiting_approval
  awaiting_approval --> approved: PR present and confirmed
  approved --> merged: explicit merge and valid evidence
```

SQLite and a static frontend keep local setup small. The database reads full aggregates, the UI shows the newest 500, and the rate limiter is process-local. Scale-out needs indexed projections, a durable job queue, and distributed authorization.
