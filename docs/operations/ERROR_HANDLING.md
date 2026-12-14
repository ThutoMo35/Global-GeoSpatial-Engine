# GGE Error and Exception Handling

## API response contract
All application errors use a predictable JSON envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request could not be validated.",
    "request_id": "correlation-id",
    "details": []
  }
}
```

- code is stable and suitable for client logic.
- message is safe for display and must not contain stack traces, SQL, secrets or internal paths.
- request_id correlates a client report with server logs.
- details contains only safe validation information; sensitive input values must not be echoed.

## HTTP mapping
400 malformed request; 401 unauthenticated; 403 forbidden; 404 not found; 409 conflict; 413 request too large; 422 schema/domain validation; 429 rate limited; 500 unexpected internal failure; 502/503/504 upstream or availability failures.

## Logging
Log exception class, route, method, request ID, status, timestamp and a redacted diagnostic. Never log passwords, bearer tokens, API keys, full sensitive geometry, private files or raw personal data. Production logs should be structured, access-controlled, retained under a documented schedule and monitored.

## Client behaviour
Clients should show the request ID for support. Retry only transient errors with bounded exponential backoff and jitter. Do not automatically retry validation, permission or other deterministic 4xx failures. Idempotency keys are required before retrying non-idempotent write operations.

## Operational response
Track error rate, latency, 4xx/5xx ratio, dependency health and saturation. Alert on unusual increases. Preserve service availability while failing safely; do not silently replace failed data sources with fabricated values.
