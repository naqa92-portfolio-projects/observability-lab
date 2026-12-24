# observability-lab

## What I built

On my personal Kubernetes cluster I wanted to find the operation behind a failed request. I instrumented an API and linked its metrics, logs and traces in Grafana. I can start from an HTTP error alert and follow a request to the payment call. [Architecture](architecture.md).

## Why I chose this design

A metric tells me how many requests failed. To investigate a specific failure I added the `trace_id` to JSON logs. This takes application instrumentation but lets me open the exact trace without guessing which request matches a timestamp. [Design decisions](decisions.md).

## What broke during deliberate fault injection

I simulated a slow database and failing payments. A single trace shows where the time went and where the exception occurred. I removed the injected faults and checked that both alerts resolved. [Diagnosis and recovery](demo.md#1-trigger-the-failure).

![Golden Signals dashboard during an incident](img/dashboard-golden-signals.png)

*The demo-api dashboard during a deliberate incident: 800 ms of latency and 20% errors injected, alert thresholds in red.*

## Explore the lab

- **Prometheus collection**: the application exposes `/metrics`, a `ServiceMonitor` declares it; node-exporter, kube-state-metrics and cAdvisor cover the cluster.
- **PromQL and alerting**: recording rules and alerts per golden signal in a `PrometheusRule`, Alertmanager routing by severity, one runbook per alert.
- **Dashboards as code**: the Golden Signals dashboard is a versioned ConfigMap, loaded by Grafana's sidecar.
- **Logs and traces**: JSON logs collected into VictoriaLogs, OpenTelemetry traces in VictoriaTraces, linked by `trace_id`.
- **One incident from end to end**: `task chaos:errors` triggers the alert, and the diagnosis goes from the dashboard to the log, then to the trace. See [Incident demo](demo.md).

## Run the lab

Prerequisites: Docker and [devbox](https://www.jetify.com/devbox), which provides kind, kubectl, Helm, Task and jq at the versions pinned in the repository.

```bash
git clone https://github.com/naqa92-portfolio-projects/observability-lab.git
cd observability-lab
devbox run -- task up       # kind cluster, stack, application: about 5 minutes
devbox run -- task verify   # checks the stack end to end
devbox run -- task grafana  # http://localhost:3000, admin / admin
```

`task verify`, about two minutes after `task up` (the lab's messages are in French):

```text
OK    cibles demo-api scrapées (up == 1)                     2
OK    métrique http_requests_total présente                 2
OK    règles d'enregistrement évaluées (débit, erreurs, p95) 3
OK    règles demo-api chargées dans vmalert                 6
OK    logs demo-api dans VictoriaLogs (5 dernières min)      10
OK    logs demo-api portant un trace_id                       10
OK    traces demo-api dans VictoriaTraces                     5
OK    Alertmanager joignable (Watchdog actif)                 1
Chaîne d'observabilité complète.
```

| Command | Effect |
|---|---|
| `task chaos:latency` | 800 ms of latency per request: `DemoApiHighLatency` |
| `task chaos:errors` | 20% of 500 responses: `DemoApiHighErrorRate` |
| `task chaos:both` | inject both faults in one call per replica |
| `task chaos:reset` | back to normal, alerts resolve |
| `task alerts` | active alerts and notifications received |
| `task down` | deletes the cluster |
