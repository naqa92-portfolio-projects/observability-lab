# Decisions

## VictoriaMetrics rather than Prometheus

**Constraint.** I wanted to keep existing Prometheus rules and dashboards while running metrics, logs and traces on one local cluster.

**Decision.** VMSingle for storage, vmagent for collection, vmalert for rules, with Prometheus objects and language.

**Why.** Same data model, same PromQL (MetricsQL is a superset of it), same exporters, same Alertmanager, same Prometheus Operator CRDs, with lower memory and disk usage. The same family covers logs (VictoriaLogs) and traces (VictoriaTraces) in a single Helm release.

**What it costs.** One more component to know (the VictoriaMetrics operator and its conversion of Prometheus CRDs). The skills remain those of Prometheus: a team coming from it finds its objects again.

**When to move to VMCluster.** VMSingle is enough below one million data points per second. Beyond that, or if losing a node must not interrupt anything, VMCluster: a `replicationFactor` of N requires at least 2N-1 vmstorage nodes.

## Prometheus Operator CRDs, not VictoriaMetrics CRDs

The application declares a `ServiceMonitor` and a `PrometheusRule`, not a `VMServiceScrape` or a `VMRule`. Its manifests stay portable to any Prometheus Operator stack; the conversion is the operator's job.

## Instrumentation with the OpenTelemetry SDK

I needed to tell a slow database call from a failed payment within one request. I used the SDK to name both spans and write the current `trace_id` to the logs. Matching timestamps alone is ambiguous under concurrent load. I maintain the instrumentation alongside the application. For an application I could not modify, I would evaluate external instrumentation such as eBPF.

## Metrics in Prometheus format, traces in OTLP

Metrics stay exposed on `/metrics` and scraped: this is the model operations teams know, and `up` tells whether the target answers. Traces leave in OTLP, the standard format every backend accepts.

## A webhook as alert receiver

Notifications go to `alert-sink`, which writes them to its logs: the lab runs without a Slack account or a secret, and the routing (`team` or `oncall`) is visible in VictoriaLogs. In production, only the receiver changes (Slack, PagerDuty, mail).
