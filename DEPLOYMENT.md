# Installation and operations

## Online validation without a local Docker installation

Use an authorized GitHub repository containing this release's validation workflow and templates on main. Enable Actions and grant a fine-grained token Actions read/write plus Contents read only for that repository. Set these in your private .env, then run python start.py in the project root. Replace the example owner and insert your own credentials.

```dotenv
VALIDATOR=github
VALIDATOR_REPO=owner/sentinelfix-ai
VALIDATOR_TOKEN=
GROQ_API_KEY=
```

The API runs on Python alone. It sends an incident key, canonical module descriptor, plan, digest and random ticket to the configured workflow. No raw log, GitHub credential or Groq key is included. Hosted jobs use disposable offline test containers and upload a short-lived report. The dispatcher verifies workflow SHA, ticket and patch digest. Public repositories may expose workflow inputs and artifacts. Use non-sensitive examples only. Set ADMIN_KEY to a random secret of at least 32 characters before allowing other users. Use a separate validator repository credential from any PR-writing credential.

For a containerized API, use docker compose -f compose.hosted.yaml up --build with .env configured. It binds loopback, mounts only its SQLite volume and uses no Docker socket. The API image was smoke-tested separately. No external hosting is configured.

## Additional variables

| Variable | Behavior |
|---|---|
| GROQ_API_KEY | Preferred Groq model path, takes precedence over generic AI_URL |
| GITHUB_BASE | Exact base branch, default main. Set review-lab only in your own test environment. |
| WEBHOOK_SECRET | At least 32 characters to enable signed intake |
| AUDIT_KEY | At least 32 characters to seal each new audit event. Use a new database when enabling. Preserve this key with encrypted backups. Earlier unsigned or differently signed incidents cannot pass the seal gate. |
| OPERATORS_FILE | Private JSON file outside version control, read per request when ADMIN_KEY is enabled |

In the operator file map each SHA-256 hex digest of a random high-entropy bearer key to an object with name, role and expires. Use a Unix expiry timestamp and one of operator, reviewer or viewer. Operator can prepare PRs, reviewer can approve and merge, viewer has read access. Delete a record to revoke. ADMIN_KEY remains the full-access administrator. Use python maintenance.py to create an integrity-checked SQLite backup in data/backups.

## Local Docker path

For local Docker use Python 3.12–3.14, a trusted Docker daemon in Linux mode and Docker Compose v2. On Windows use Docker Desktop. From the extracted archive run python start.py. It creates .venv, installs the API, builds the validator and serves static files and FastAPI on 127.0.0.1:8765. The validator is ephemeral. Compose builds the image and the host launches separate constrained containers via sandbox.py. Never mount a Docker socket in the runner.

For a managed internal evaluation, provision the environment once and run the following with its interpreter activated. Use one worker only.

```sh
python -m pip install -r requirements.txt
docker compose build
python -m uvicorn app:app --host 127.0.0.1 --port 8765 --workers 1 --no-access-log
```

GET /health checks liveness. GET /api/ready with X-Console set to 1 verifies storage and the local image. Configure any operator key before probing protected endpoints. Check /api/metrics and structured request logs for errors. Stop with Ctrl+C and wait for active tasks. If validation is unavailable, check Docker permissions and rebuild. Never run a fallback on the host.

## Configuration

Copy .env.example to .env or inject secrets from the operator's secret manager. Keep .env outside version control. Restart after changes.

| Variable | Meaning |
|---|---|
| SF_DB | SQLite file, default data/incidents.db. Create its parent first. Use a separate file per environment. |
| ADMIN_KEY | Random operator secret of at least 32 characters for connected mode. Enables authentication on all API calls. |
| VIEWER_KEY | Optional distinct read-only key of at least 32 characters with admin authentication enabled |
| GITHUB_REPO | Authorized owner/name. Blank selects simulation. |
| GITHUB_TOKEN | Fine-grained credential limited to this one sandbox repo. Grant contents and pull request writes and check reads. Never grant protection bypass. |
| AI_URL | Optional HTTPS chat completions endpoint supporting JSON objects |
| AI_MODEL, AI_KEY | Provider model ID and secret. Only canonical synthetic signals and predefined explanations leave the host. Provider charges may apply. |

Use a dedicated GitHub test repository with the exact fixtures/ files in LF format, no generated tests yet, and its own trusted CI on the configured protected base. Do not use this submission repository as the mutation target. The adapter creates a real branch only at PR creation. Require checks and independent reviewer rules in GitHub. Approve only after reviewing the exact diff. The application blocks missing, unsuccessful or truncated check runs. Changed head or base requires fresh review. The API key authenticates an operator, but does not constitute an independent GitHub reviewer. Check remote state before retrying an interrupted operation. The signed intake accepts a normalized log event, not the GitHub webhook protocol.

## Recovery and TLS

Stop the application before copying the SQLite file. Keep encrypted backups and release tags together. Restore a copy to a new path, run SQLite PRAGMA integrity_check and set SF_DB to that path. On startup the app initializes version 1 transactionally and refuses newer versions. For rollback restore the matching pre-upgrade backup and release, then rebuild. Restarted jobs are marked failed. Inspect the audit and GitHub before resubmitting.

Local use needs no reverse proxy. For an internal staging network terminate HTTPS at a managed proxy with access controls, set the upstream Host to localhost, disallow cross-origin access, limit bodies to 64 KiB and keep the upstream port private. No CORS origins are enabled. Require operator authentication. This configuration has not been deployed to production. Multi-user production requires stronger identity, isolated worker infrastructure and immutable audit storage.
