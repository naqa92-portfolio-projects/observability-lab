# Architecture

Un cluster kind à un nœud, une seule release Helm pour toute la chaîne, et une application instrumentée comme un service de production.

```mermaid
flowchart LR
    subgraph demo[namespace demo]
        loadgen[loadgen<br/>5 req/s] --> api[demo-api<br/>2 réplicas]
        sink[alert-sink]
    end
    subgraph monitoring[namespace monitoring]
        vmagent[vmagent] -->|remote write| vmsingle[(VMSingle<br/>métriques)]
        vmalert[vmalert] -->|PromQL| vmsingle
        vmalert -->|alertes| am[Alertmanager]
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

## Les trois signaux

| Signal | Émis par demo-api | Collecté par | Stocké dans |
|---|---|---|---|
| Métriques | `/metrics` au format Prometheus (`prometheus_client`) : `http_requests_total`, `http_request_duration_seconds`, `http_requests_in_flight` | vmagent, via un `ServiceMonitor` | VMSingle |
| Traces | SDK OpenTelemetry, export OTLP HTTP : un span serveur, un span base de données, un span métier | push direct | VTSingle |
| Logs | JSON sur stdout, avec `trace_id` et `span_id` du span courant | VLAgent (collecteur Kubernetes) | VLSingle |

S'y ajoutent les métriques de la plateforme fournies par la stack : node-exporter, kube-state-metrics, cAdvisor (kubelet), API server, CoreDNS.

## Compatibilité Prometheus

Tout ce qui se configure est au format Prometheus :

- **Collecte** : un `ServiceMonitor` (`monitoring.coreos.com/v1`), converti en `VMServiceScrape` par l'opérateur VictoriaMetrics.
- **Règles** : une `PrometheusRule`, convertie en `VMRule` et évaluée par vmalert ; les expressions sont du PromQL.
- **Alerting** : Alertmanager, la configuration de routage est celle de Prometheus.
- **Grafana** : VMSingle est déclaré comme une datasource de type `prometheus`.

Remplacer VictoriaMetrics par Prometheus ne changerait ni l'application, ni les manifestes, ni les dashboards. Le choix est expliqué dans [Décisions](decisions.md).

## Corrélations dans Grafana

Les datasources sont reliées pour passer d'un signal à l'autre pendant une enquête : depuis un log, le `trace_id` ouvre la trace ; depuis une trace, les logs du même `trace_id`. Le dashboard « demo-api — Golden Signals » ouvre les traces du service.
