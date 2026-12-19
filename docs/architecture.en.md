# Architecture

A single-node kind cluster, one Helm release for the whole stack, and an application instrumented like a production service.

```mermaid
flowchart LR
    subgraph demo[demo namespace]
        loadgen[loadgen<br/>5 req/s] --> api[demo-api<br/>2 replicas]
        sink[alert-sink]
    end
    subgraph monitoring[monitoring namespace]
        vmagent[vmagent] -->|remote write| vmsingle[(VMSingle<br/>metrics)]
        vmalert[vmalert] -->|PromQL| vmsingle
        vmalert -->|alerts| am[Alertmanager]
        vlagent[VLAgent] --> vlsingle[(VLSingle<br/>logs)]
        vtsingle[(VTSingle<br/>traces)]
        grafana[Grafana]
    end
    api -.->|/metrics, ServiceMonitor| vmagent
    api -->|OTLP HTTP| vtsingle
    api -.->|stdout JSON| vlagent
    am -->|webhook team / oncall| sink
    grafana --> vmsingle & vlsingle & vtsingle & am
```

## The three signals

| Signal | Emitted by demo-api | Collected by | Stored in |
|---|---|---|---|
| Metrics | `/metrics` in Prometheus format (`prometheus_client`): `http_requests_total`, `http_request_duration_seconds`, `http_requests_in_flight` | vmagent, through a `ServiceMonitor` | VMSingle |
| Traces | OpenTelemetry SDK, OTLP HTTP export: a server span, a database span, a business span | direct push | VTSingle |
| Logs | JSON on stdout, with the `trace_id` and `span_id` of the current span | VLAgent (Kubernetes collector) | VLSingle |

On top of that come the platform metrics provided by the stack: node-exporter, kube-state-metrics, cAdvisor (kubelet), API server, CoreDNS.

## Prometheus compatibility

Everything you configure uses the Prometheus format:

- **Collection**: a `ServiceMonitor` (`monitoring.coreos.com/v1`), converted into a `VMServiceScrape` by the VictoriaMetrics operator.
- **Rules**: a `PrometheusRule`, converted into a `VMRule` and evaluated by vmalert; expressions are PromQL.
- **Alerting**: Alertmanager, with the same routing configuration as Prometheus.
- **Grafana**: VMSingle is declared as a `prometheus` datasource.

Replacing VictoriaMetrics with Prometheus would change neither the application, nor the manifests, nor the dashboards. The choice is explained in [Decisions](decisions.md).

## Correlations in Grafana

Datasources are linked so you can move from one signal to another during an investigation: from a log, the `trace_id` opens the trace; from a trace, the logs with the same `trace_id`. The "demo-api — Golden Signals" dashboard opens the service's traces.
