# Incident note and investigation checklist

## Evidence from the deployed service

A scheduler reported HTTP 503 on 2026-12-31 at 16:30:02 UTC. Earlier proxy errors were observed in separate API checks. No correlated response body or application trace was available to establish the original cause. The incident affected at least one scheduled execution. The evidence does not establish a storefront outage or lost transactions.

## Investigation sequence

1. Record the scheduled time, actual request time and response status in UTC. Check nearby executions for recurrence.
2. Match the request to the origin access log. If absent, check log coverage and routing, then review provider events. If present, correlate application errors by time and stage.
3. For denied requests, check the configured method and secret reference. Keep header values out of tickets. For repeated skips, compare execution duration with the schedule interval.
4. For upstream failures, distinguish a returned HTTP response from a connection error or timeout. Retry only bounded reads. Check delivery state before repeating notifications.
5. Verify a fresh observation or a confirmed successful read of existing data. Check the next scheduled run and inspect duplicate counts before closing.

## Optional Splunk exercise

Generate synthetic events with `python monitor.py`. Import the JSON lines into a lab index named edge_lab with JSON extraction and use the timestamp field for event time. Searches below are examples for local validation. No production SIEM connection is included.

### Break down collector outcomes

```spl
index=edge_lab service=collector
| stats count AS runs max(attempts) AS max_reads by status outcome
```

One replay should produce five rows. Three rows share status 200 but have different outcomes.

### Investigate repeated denied requests

```spl
index=edge_lab service=collector outcome=denied
| bin _time span=5m
| stats count AS denied by _time service
| where denied >= 3
```

One replay should produce no alert. Three replays in one five-minute bucket should match. A misconfigured scheduler can also trigger this threshold. Check recent configuration changes before escalating. The sample lacks client identifiers, so it cannot attribute requests to an individual.
