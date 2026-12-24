# Deliberate failure injection in the lab

This exercise deliberately injects two faults into a local Kubernetes cluster to test detection, diagnosis and recovery.

## 1. Trigger the failure

```bash
devbox run -- task chaos:both
```

I injected 800 ms of latency into `db.select order` and a 20% failure probability into `payment.authorize`. Use `chaos:both` to set both on every replica. Running `chaos:latency` followed by `chaos:errors` resets latency to zero.

## 2. Detection: the dashboard

![Golden Signals dashboard](img/dashboard-golden-signals.png)

Within a minute, the four golden signals tell the story:

- **Errors**: the share of 5xx goes from 0 to about 20%, above the 5% threshold.
- **Latency**: p95 goes from about 50 ms to nearly a second, above the 500 ms threshold.
- **Traffic**: throughput drops; the load generator waits for each response, so a slower API serves fewer requests.
- **Saturation**: CPU and memory stay flat. I checked the time spent in each operation before considering more replicas.

The last panel shows what was injected: in real life, it would be the deployments line.

## 3. Alert: Alertmanager

![Alertmanager](img/alertmanager.png)

After one minute above the threshold (`for: 1m`), vmalert fires both alerts. Alertmanager routes them by severity: the critical error to `oncall`, the latency to `team`. Notifications reach `alert-sink` (summaries are in French):

```json
{"msg": "alert received", "receiver": "oncall", "status": "firing", "alertname": "DemoApiHighErrorRate", "severity": "critical", "summary": "18.64% des requêtes de demo-api en erreur 5xx"}
{"msg": "alert received", "receiver": "team", "status": "firing", "alertname": "DemoApiHighLatency", "severity": "warning", "summary": "p95 de demo-api à 975ms"}
```

## 4. Diagnosis: from log to trace

![Error logs in VictoriaLogs](img/logs.png)

The alert's runbook leads to the logs: `service:demo-api level:ERROR` in VictoriaLogs gives the message (`payment backend unavailable`) and, for each request, its `trace_id`.

![Failing trace in VictoriaTraces](img/trace.png)

The `trace_id` opens the trace. It locates both failures: 829 ms out of 840 in `db.select order` (the latency), and the exception on `payment.authorize` (the error). From the trace, "Related logs" goes back to the logs of the same request.

## 5. Back to normal

The trace identified two separate injected faults. I removed both without restarting the API so I could keep following the same replicas. I checked the notifications again after the metrics window and alert evaluations caught up.

```bash
devbox run -- task chaos:reset
devbox run -- task alerts
```

On replay, `alert-sink` recorded these transitions. The summary can still show the last value above the threshold. Check `status` to confirm resolution.

```text
DemoApiHighLatency    team    firing → resolved
DemoApiHighErrorRate  oncall  firing → resolved
```
