# observability-lab

Chaîne d'observabilité compatible Prometheus sur Kubernetes, lancée en une commande sur kind : métriques, logs, traces, dashboards Grafana et alerting, autour d'une application instrumentée.

**Documentation : https://naqa92-portfolio-projects.github.io/observability-lab/**

🇬🇧 English documentation: https://naqa92-portfolio-projects.github.io/observability-lab/en/

![Dashboard Golden Signals pendant un incident](docs/img/dashboard-golden-signals.png)

| | |
|---|---|
| Métriques | VictoriaMetrics (vmagent, VMSingle, vmalert), `ServiceMonitor` et `PrometheusRule` Prometheus Operator, node-exporter, kube-state-metrics |
| Alerting | PromQL par golden signal, Alertmanager routé par sévérité, runbooks |
| Logs | VictoriaLogs, logs JSON avec `trace_id` |
| Traces | OpenTelemetry SDK, OTLP, VictoriaTraces |
| Visualisation | Grafana, dashboards as code, corrélations logs et traces |

```bash
devbox run -- task up       # cluster kind, stack, application
devbox run -- task verify   # vérification de bout en bout
devbox run -- task grafana  # http://localhost:3000 (admin / admin)
devbox run -- task chaos:errors   # provoque un incident
```

Démo pas à pas, architecture et décisions : voir la [documentation](https://naqa92-portfolio-projects.github.io/observability-lab/).
