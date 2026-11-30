# Décisions

## VictoriaMetrics plutôt que Prometheus

**Contexte.** La stack vient de taloslab, ma plateforme Kubernetes personnelle, où elle tourne en continu.

**Décision.** VMSingle pour le stockage, vmagent pour la collecte, vmalert pour les règles, avec les objets et le langage de Prometheus.

**Pourquoi.** Même modèle de données, même PromQL (MetricsQL en est un sur-ensemble), mêmes exporters, même Alertmanager, mêmes CRDs Prometheus Operator, avec une consommation mémoire et disque plus faible. La même famille couvre logs (VictoriaLogs) et traces (VictoriaTraces) dans une seule release Helm.

**Ce que ça coûte.** Une brique de plus à connaître (l'opérateur VictoriaMetrics et sa conversion des CRDs Prometheus). Les compétences restent celles de Prometheus : une équipe qui en vient retrouve ses objets.

## Les CRDs Prometheus Operator, pas les CRDs VictoriaMetrics

L'application déclare un `ServiceMonitor` et une `PrometheusRule`, pas un `VMServiceScrape` ni une `VMRule`. Ses manifestes restent portables vers n'importe quelle stack Prometheus Operator ; la conversion est le travail de l'opérateur.

## Instrumentation par le SDK OpenTelemetry

Dans taloslab, j'ai d'abord tracé les applications par eBPF, sans toucher au code. Les sondes perturbaient les processus instrumentés, ce que j'ai prouvé par un test A/B sur un pod, pour environ 350 Mi de mémoire par nœud. Pour une application dont on contrôle le code, le SDK fait mieux sans privilège : c'est ce que demo-api utilise.

## Des métriques au format Prometheus, des traces en OTLP

Les métriques restent exposées sur `/metrics` et scrapées : c'est le modèle que les équipes d'exploitation connaissent, et `up` dit si la cible répond. Les traces partent en OTLP, le format standard que tous les backends acceptent.

## Un webhook comme récepteur d'alertes

Les notifications partent vers `alert-sink`, qui les écrit dans ses logs : le lab se lance sans compte Slack ni secret, et on voit le routage (`team` ou `oncall`) dans VictoriaLogs. En production, seul le récepteur change (Slack, PagerDuty, mail).
