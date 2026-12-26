# Alerting

## Règles

Les règles de demo-api sont dans [`k8s/app/alerts.yaml`](https://github.com/naqa92-portfolio-projects/observability-lab/blob/main/k8s/app/alerts.yaml), une `PrometheusRule` en deux groupes.

**Enregistrement** : les agrégats que les alertes et le dashboard relisent, calculés une fois toutes les 30 s.

| Série | PromQL |
|---|---|
| `job:http_requests:rate1m` | `sum by (job) (rate(http_requests_total[1m]))` |
| `job:http_requests_errors:ratio1m` | part des réponses `5xx` sur la minute |
| `job:http_request_duration_seconds:p95_1m` | `histogram_quantile(0.95, …)` sur l'histogramme de durée |

**Alertes** : une par golden signal qui touche l'utilisateur, chacune avec son lien de runbook.

| Alerte | Condition | Pendant | Sévérité |
|---|---|---|---|
| `DemoApiDown` | aucune cible `demo-api` ne répond au scrape | 1 min | critical |
| `DemoApiHighErrorRate` | plus de 5 % de `5xx` | 1 min | critical |
| `DemoApiHighLatency` | p95 au-dessus de 500 ms | 1 min | warning |
| `DemoApiOOMKilled` | conteneur tué par manque de mémoire dans les 10 dernières minutes | immédiat | warning |

Les fenêtres sont courtes pour que la démo se joue en quelques minutes ; sur un vrai service, on les allonge (5 à 15 min) ou on passe à des alertes de burn rate sur un SLO.

S'y ajoutent les règles par défaut de la stack (kube-prometheus) : nœuds, pods, kubelet, stockage, etc.

## Routage

```yaml
route:
  receiver: team                 # par défaut : l'équipe, en heures ouvrées
  group_by: [alertname, namespace]
  routes:
    - matchers: ['severity="critical"']
      receiver: oncall           # le critique réveille l'astreinte
    - matchers: ['alertname=~"Watchdog|InfoInhibitor"']
      receiver: blackhole        # Watchdog prouve que la chaîne marche, on ne le notifie pas
```

Les deux récepteurs sont des webhooks vers `alert-sink`, qui écrit chaque notification dans ses logs. `task alerts` montre les alertes actives et les dernières notifications reçues.
