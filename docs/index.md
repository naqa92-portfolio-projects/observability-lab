# observability-lab

## Ce que j’ai construit

Sur mon cluster Kubernetes personnel, je voulais retrouver l’opération qui fait échouer une requête. J’ai instrumenté une API et relié ses métriques, ses logs et ses traces dans Grafana. Depuis une alerte sur les erreurs HTTP, je peux remonter jusqu’à l’appel de paiement. [Voir le parcours](architecture.md).

## Pourquoi ce choix

Une métrique indique combien de requêtes échouent. Pour comprendre un échec précis, j’ai ajouté le `trace_id` aux logs JSON. Il faut instrumenter l’application, mais je peux ouvrir la trace exacte sans deviner quelle requête correspond à l’heure du log. [Décisions](decisions.md).

## Panne volontairement provoquée en lab

J’ai simulé une base lente et des paiements en échec. La trace d’une même requête montre où le temps est passé et où l’exception est apparue. J’ai retiré les injections et contrôlé la résolution des alertes. [Diagnostic et retour à la normale](demo.md#1-provoquer-la-panne).

![Dashboard Golden Signals pendant un incident](img/dashboard-golden-signals.png)

*Le dashboard de demo-api pendant un incident provoqué : 800 ms de latence et 20 % d'erreurs injectées, seuils d'alerte en rouge.*

## Explorer le lab

- **Collecte Prometheus** : l'application expose `/metrics`, un `ServiceMonitor` la déclare ; node-exporter, kube-state-metrics et cAdvisor couvrent le cluster.
- **PromQL et alerting** : règles d'enregistrement et alertes par golden signal dans une `PrometheusRule`, routage Alertmanager par sévérité, un runbook par alerte.
- **Dashboards as code** : le dashboard Golden Signals est un ConfigMap versionné, chargé par le sidecar de Grafana.
- **Logs et traces** : logs JSON collectés dans VictoriaLogs, traces OpenTelemetry dans VictoriaTraces, reliés par le `trace_id`.
- **Un incident de bout en bout** : `task chaos:errors` déclenche l'alerte, le diagnostic passe du dashboard au log, puis à la trace. Voir [Démo d'incident](demo.md).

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
| `task chaos:both` | les deux pannes en un seul appel par réplique |
| `task chaos:reset` | retour à la normale, les alertes se résolvent |
| `task alerts` | alertes actives et notifications reçues |
| `task down` | supprime le cluster |
