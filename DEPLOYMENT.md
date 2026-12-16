# Installation and operations

Use Python 3.12–3.14, a trusted Docker daemon in Linux mode and Docker Compose v2. On Windows use Docker Desktop. From the extracted archive run python start.py. It creates .venv, installs the API, builds the validator and serves static files and FastAPI on 127.0.0.1:8765. The validator is ephemeral. Compose builds the image and the host launches separate constrained containers via sandbox.py. Never mount a Docker socket in the runner.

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

Use a dedicated GitHub test repository with the exact fixtures/ files in LF format, no generated tests yet, and its own trusted CI on protected main. Do not use this submission repository as the mutation target. The adapter creates a real branch only at PR creation. Require checks and independent reviewer rules in GitHub. Approve only after reviewing the exact diff. The application blocks missing, unsuccessful or truncated check runs. Changed head or base requires fresh review. The API key authenticates an operator, but does not constitute an independent GitHub reviewer. Check remote state before retrying an interrupted operation. The demo deliberately has no webhook receiver.

## Recovery and TLS

Stop the application before copying the SQLite file. Keep encrypted backups and release tags together. Restore a copy to a new path, run SQLite PRAGMA integrity_check and set SF_DB to that path. On startup the app initializes version 1 transactionally and refuses newer versions. For rollback restore the matching pre-upgrade backup and release, then rebuild. Restarted jobs are marked failed. Inspect the audit and GitHub before resubmitting.

Local use needs no reverse proxy. For an internal staging network terminate HTTPS at a managed proxy with access controls, set the upstream Host to localhost, disallow cross-origin access, limit bodies to 64 KiB and keep the upstream port private. No CORS origins are enabled. Require operator authentication. This configuration has not been deployed to production. Multi-user production requires stronger identity, isolated worker infrastructure and immutable audit storage.
