# Edge routing and scheduled service monitoring

**Network operations · SOC triage · Python · Cloudflare Workers · SQLite**

A scheduled collector returned HTTP 503. The scheduler recorded the failure but did not identify the failing component. I used that incident to improve diagnostics in a live web application and built this offline lab to demonstrate how I investigate similar incidents.

**Quick review** — [Routing logic](worker.mjs) · [Collector replay](monitor.py) · [Incident runbook and Splunk searches](TRIAGE.md)

## Architecture

```mermaid
flowchart LR
    B[Browser] -->|GET /go/*| W[Cloudflare Worker]
    W -->|302 Location| B
    B -->|New HTTPS request| A[Web application]
    S[Scheduler] -->|Authenticated POST| C[Python collector]
    C -->|Read metrics| D[External API]
    C -->|Store observations| Q[(SQLite)]
    C -->|Notify admin| T[Telegram]
```

The browser follows the redirect. The Worker constructs a fixed-host destination and discards incoming query parameters. Its route only handles the short-link prefix. A successful redirect alone says nothing about whether the application recorded a visit.

## Production engineering and public lab

| Area | Deployed project | Reproducible here |
|---|---|---|
| Edge routing | Scoped a Worker to a dedicated URL prefix | Adapted module using a reserved example domain, six destinations and 64-bit identifiers |
| Scheduled jobs | Added secret validation, file locking, bounded read retries and stage-specific failures | In-process lock, random test key and simulated timeouts |
| Data integrity | Used SQLite uniqueness constraints to deduplicate observations | One in-memory table with a unique event ID |
| Operations | Integrated scheduled checks and Telegram reports | Synthetic JSON events and proposed Splunk searches |

This repository contains selected, adapted components. The application, customer records, credentials and deployment configuration stay private. The lab lock protects one process only. The example links encode identifiers and confer no authorization.

## Run locally

Use Python 3.10+ and Node.js 22+ from the repository root. No dependencies or cloud account required. On Windows, substitute `py` for `python` if needed.

```sh
python -m unittest -v
node --test worker.test.mjs
python monitor.py
```

The first two commands run four Python and three JavaScript tests. The routing test covers 24 valid combinations plus separate checks for rejected requests. The replay emits five JSON lines.

| Status | Outcome | Read attempts | Operator interpretation |
|---|---|---:|---|
| 403 | denied | 0 | Authentication or method check failed |
| 200 | overlap_skipped | 0 | Another run holds the lock |
| 503 | dependency_timeout | 2 | The simulated dependency timed out twice |
| 200 | saved | 2 | The retry recovered and stored an observation |
| 200 | duplicate | 1 | The observation was already stored |

**Monitoring decision** — Track the last successful collection separately from the HTTP success rate. Repeated skips can hide stale data. Never infer the cause of the original 503 from the simulated timeout.

## Design references

- [Cloudflare route precedence](https://developers.cloudflare.com/workers/configuration/routing/routes/)
- [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- [SQLite conflict resolution](https://www.sqlite.org/lang_conflict.html)
