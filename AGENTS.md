# Working on SentinelFix

Run commands at the repository root with Python 3.12–3.14 and Docker Linux containers.
Use a disposable database and synthetic inputs for verification. Never commit credentials, database files or raw user logs.

- Keep the HTTP state machine in app.py. Validate every transition server-side, including negative tests.
- Keep executable examples in cases.py and fixtures. Treat model responses as advisory text only.
- Keep Docker runs unprivileged and offline. Never add a socket mount or a fallback that executes samples on the host.
- For fixture changes, update source references and demonstrate a failing baseline and passing repair. Keep the same tests on both sides.
- Build with docker compose build and run python -m pytest tests -v. For changes to web, run node tests/browser.cjs against a local demo.
- Document actual evidence and unavailable integrations. Require explicit operator approval for remote merges.
