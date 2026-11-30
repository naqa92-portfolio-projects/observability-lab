# observability-lab

Une chaîne d'observabilité complète, compatible Prometheus, qui se lance en une commande sur un cluster kind : métriques, logs, traces, dashboards et alerting, autour d'une application instrumentée comme un service de production.

![Dashboard Golden Signals pendant un incident](img/dashboard-golden-signals.png)

*Le dashboard de demo-api pendant un incident provoqué : 800 ms de latence et 20 % d'erreurs injectées, seuils d'alerte en rouge.*

## Ce que le lab montre

- **Collecte Prometheus** : l'application expose `/metrics`, un `ServiceMonitor` la déclare ; node-exporter, kube-state-metrics et cAdvisor couvrent le cluster.
- **PromQL et alerting** : règles d'enregistrement et alertes par golden signal dans une `PrometheusRule`, routage Alertmanager par sévérité, un runbook par alerte.
- **Dashboards as code** : le dashboard Golden Signals est un ConfigMap versionné, chargé par le sidecar de Grafana.
- **Logs et traces** : logs JSON collectés dans VictoriaLogs, traces OpenTelemetry dans VictoriaTraces, reliés par le `trace_id`.
- **Un incident de bout en bout** : `task chaos:errors` déclenche l'alerte, le diagnostic passe du dashboard au log, puis à la trace. Voir [Démo d'incident](demo.md).

La stack vient de taloslab, ma plateforme Kubernetes personnelle, réduite ici à l'observabilité. Pourquoi VictoriaMetrics et ce que ça change pour une équipe Prometheus : [Décisions](decisions.md).

## Lancer le lab

Prérequis : Docker et [devbox](https://www.jetify.com/devbox), qui fournit kind, kubectl, Helm, Task et jq aux versions du dépôt.

```bash
git clone https://github.com/naqa92-portfolio-projects/observability-lab.git
cd observability-lab
devbox run -- task up       # cluster kind, stack, application : environ 5 minutes
devbox run -- task verify   # vérifie la chaîne de bout en bout
devbox run -- task grafana  # http://localhost:3000, admin / admin
```

`task verify`, environ deux minutes après `task up` :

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

| Commande | Effet |
|---|---|
| `task chaos:latency` | 800 ms de latence par requête : `DemoApiHighLatency` |
| `task chaos:errors` | 20 % de réponses 500 : `DemoApiHighErrorRate` |
| `task chaos:reset` | retour à la normale, les alertes se résolvent |
| `task alerts` | alertes actives et notifications reçues |
| `task down` | supprime le cluster |
