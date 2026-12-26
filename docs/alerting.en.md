# Alerting

## Rules

demo-api's rules are in [`k8s/app/alerts.yaml`](https://github.com/naqa92-portfolio-projects/observability-lab/blob/main/k8s/app/alerts.yaml), a `PrometheusRule` with two groups.

**Recording**: the aggregates that alerts and the dashboard read, computed once every 30 s.

| Series | PromQL |
|---|---|
| `job:http_requests:rate1m` | `sum by (job) (rate(http_requests_total[1m]))` |
| `job:http_requests_errors:ratio1m` | share of `5xx` responses over the minute |
| `job:http_request_duration_seconds:p95_1m` | `histogram_quantile(0.95, …)` on the duration histogram |

**Alerts**: one per golden signal that affects the user, each with its runbook link.

| Alert | Condition | For | Severity |
|---|---|---|---|
| `DemoApiDown` | no `demo-api` target answers the scrape | 1 min | critical |
| `DemoApiHighErrorRate` | more than 5% of `5xx` | 1 min | critical |
| `DemoApiHighLatency` | p95 above 500 ms | 1 min | warning |
| `DemoApiOOMKilled` | container killed for lack of memory in the last 10 minutes | immediate | warning |

Windows are short so the demo plays out in a few minutes; on a real service, you would lengthen them (5 to 15 min) or move to burn-rate alerts on an SLO.

On top of these come the stack's default rules (kube-prometheus): nodes, pods, kubelet, storage, etc.

## Routing

```yaml
route:
  receiver: team                 # default: the team, during working hours
  group_by: [alertname, namespace]
  routes:
    - matchers: ['severity="critical"']
      receiver: oncall           # critical alerts wake up the on-call engineer
    - matchers: ['alertname=~"Watchdog|InfoInhibitor"']
      receiver: blackhole        # Watchdog proves the chain works, no need to notify it
```

Both receivers are webhooks to `alert-sink`, which writes each notification to its logs. `task alerts` shows active alerts and the latest notifications received.
