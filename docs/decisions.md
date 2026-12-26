# Décisions

## VictoriaMetrics plutôt que Prometheus

**Contrainte.** Je voulais conserver les règles et tableaux de bord Prometheus tout en réunissant métriques, logs et traces sur un cluster local.

**Décision.** VMSingle pour le stockage, vmagent pour la collecte, vmalert pour les règles, avec les objets et le langage de Prometheus.

**Pourquoi.** Même modèle de données, même PromQL (MetricsQL en est un sur-ensemble), mêmes exporters, même Alertmanager, mêmes CRDs Prometheus Operator, avec une consommation mémoire et disque plus faible. La même famille couvre logs (VictoriaLogs) et traces (VictoriaTraces) dans une seule release Helm.

**Ce que ça coûte.** Une brique de plus à connaître (l'opérateur VictoriaMetrics et sa conversion des CRDs Prometheus). Les compétences restent celles de Prometheus : une équipe qui en vient retrouve ses objets.

**Quand passer à VMCluster.** VMSingle suffit sous un million de points par seconde. Au-delà, ou si la perte d'un nœud ne doit rien couper, VMCluster : avec un `replicationFactor` de N, il faut au moins 2N-1 vmstorage.

## Les CRDs Prometheus Operator, pas les CRDs VictoriaMetrics

L'application déclare un `ServiceMonitor` et une `PrometheusRule`, pas un `VMServiceScrape` ni une `VMRule`. Ses manifestes restent portables vers n'importe quelle stack Prometheus Operator ; la conversion est le travail de l'opérateur.

## Instrumentation par le SDK OpenTelemetry

Je voulais distinguer un accès lent à la base d’un paiement en échec dans une même requête. Avec le SDK, j’ai nommé les deux spans et inscrit le `trace_id` courant dans les logs. Un rapprochement par heure devient ambigu quand plusieurs requêtes arrivent ensemble. Je dois maintenir cette instrumentation avec le code. Pour une application que je ne pourrais pas modifier, j’étudierais une instrumentation externe par eBPF.

## Des métriques au format Prometheus, des traces en OTLP

Les métriques restent exposées sur `/metrics` et scrapées : c'est le modèle que les équipes d'exploitation connaissent, et `up` dit si la cible répond. Les traces partent en OTLP, le format standard que tous les backends acceptent.

## Un webhook comme récepteur d'alertes

Les notifications partent vers `alert-sink`, qui les écrit dans ses logs : le lab se lance sans compte Slack ni secret, et on voit le routage (`team` ou `oncall`) dans VictoriaLogs. En production, seul le récepteur change (Slack, PagerDuty, mail).
