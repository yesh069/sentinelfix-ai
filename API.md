# API

## New endpoints

| Request | Purpose |
|---|---|
|GET /api/workspace|List permitted paths and base revision for the configured target|
|GET /api/workspace?path=examples/recent.py|Return a supported standalone example only|
|GET /api/incidents/{id}/status|Check optional audit seals and read current PR state|
|POST /api/incidents/{id}/autofix|Investigate, propose and validate, stopping before PR creation|
|POST /api/incidents/{id}/reject|Discard a pre-PR proposal and clear validation evidence|
|POST /api/intake|Create or deduplicate a signed event without operator credentials|

For custom functions post JSON with fields path, source, log and zero_on_boundary set to true. Source must follow the two-line format in DEMO_GUIDE.md. The server discards raw log text and preserves the canonical module. On hosted validation the module goes to the configured validator. The original synthetic case keys are catalog, billing, cart, orders, config, conversion and recent.

Signed intake is the only exception to console authentication. Enable WEBHOOK_SECRET. Send a JSON object with log only. X-Timestamp is the current 10-digit Unix second within five minutes, X-Delivery is a unique ID of 8–64 alphanumeric characters, underscores or hyphens. X-Signature is the lowercase hex HMAC-SHA256 with WEBHOOK_SECRET over the exact bytes timestamp + "." + delivery + "." + raw_body. Replayed delivery IDs return the previous incident for the same normalized key. Intake never automatically publishes or merges.

Use the loopback origin and X-Console header set to 1 for all /api requests. When configured, send Authorization with Bearer and the operator key. Viewer credentials permit GET only. POST requests require Content-Length, up to 65536 bytes, with a shared 120 per minute limit.

| Method | Path | Purpose |
|---|---|---|
|GET|/health|Liveness|
|GET|/api/ready|Readable database and Docker image|
|GET|/api/metrics|Request totals, errors, elapsed milliseconds and active jobs|
|GET|/api/incidents|List by q, offset and limit (1–500) for configured target|
|POST|/api/incidents|One of case or log, optional Idempotency-Key|
|GET|/api/incidents/{id}|Current aggregate, busy operation and error|
|POST|/api/incidents/{id}/{action}|investigate, patch, validate, pr, approve or merge|
|GET|/api/incidents/{id}/report|Download JSON evidence|

```sh
curl -H 'X-Console: 1' -H 'Content-Type: application/json' -d '{"case":"catalog"}' http://127.0.0.1:8765/api/incidents
```

Actions accept an empty JSON object. Approval additionally requires X-Approve equal to the decimal incident ID after human review. Poll detail until busy is absent. Check state and error before proceeding. The initial HTTP 200 acknowledges a reservation where work is asynchronous. Errors include 401 for missing credentials, 403 for forbidden operations, 404 for absent incidents, 409 for transition conflicts, 413 for size, 422 for invalid input, 429 for capacity and 503 for unavailable storage or readiness. Reuse a creation key only for the same normalized incident. Remote writes are never retried automatically.
