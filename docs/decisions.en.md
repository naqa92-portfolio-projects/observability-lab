# Decisions

## VictoriaMetrics rather than Prometheus

**Context.** The stack comes from taloslab, my personal Kubernetes platform, where it runs continuously.

**Decision.** VMSingle for storage, vmagent for collection, vmalert for rules, with Prometheus objects and language.

**Why.** Same data model, same PromQL (MetricsQL is a superset of it), same exporters, same Alertmanager, same Prometheus Operator CRDs, with lower memory and disk usage. The same family covers logs (VictoriaLogs) and traces (VictoriaTraces) in a single Helm release.

**What it costs.** One more component to know (the VictoriaMetrics operator and its conversion of Prometheus CRDs). The skills remain those of Prometheus: a team coming from it finds its objects again.

## Prometheus Operator CRDs, not VictoriaMetrics CRDs

The application declares a `ServiceMonitor` and a `PrometheusRule`, not a `VMServiceScrape` or a `VMRule`. Its manifests stay portable to any Prometheus Operator stack; the conversion is the operator's job.

## Instrumentation with the OpenTelemetry SDK

In taloslab, I first traced applications with eBPF, without touching the code. The probes disturbed the instrumented processes, which I proved with an A/B test on a pod, for about 350 Mi of memory per node. For an application whose code you control, the SDK does better without privileges: this is what demo-api uses.

## Metrics in Prometheus format, traces in OTLP

Metrics stay exposed on `/metrics` and scraped: this is the model operations teams know, and `up` tells whether the target answers. Traces leave in OTLP, the standard format every backend accepts.

## A webhook as alert receiver

Notifications go to `alert-sink`, which writes them to its logs: the lab runs without a Slack account or a secret, and the routing (`team` or `oncall`) is visible in VictoriaLogs. In production, only the receiver changes (Slack, PagerDuty, mail).
