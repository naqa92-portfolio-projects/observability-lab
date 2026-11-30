#!/usr/bin/env bash
# Vérifie la chaîne de bout en bout en interrogeant chaque composant par le proxy de l'API Kubernetes.
set -euo pipefail

svc() { kubectl get --raw "/api/v1/namespaces/monitoring/services/http:$1/proxy$2"; }
failures=0
check() {
  local name=$1 got=$2 want=$3
  if [ "$got" -ge "$want" ]; then printf 'OK    %-55s %s\n' "$name" "$got"
  else printf 'ECHEC %-55s %s (attendu >= %s)\n' "$name" "$got" "$want"; failures=$((failures + 1)); fi
}
query() { svc vmsingle-vmks:8428 "/api/v1/query?query=$(jq -rn --arg q "$1" '$q|@uri')" | jq -r '.data.result | length'; }

check "cibles demo-api scrapées (up == 1)" "$(query 'up{job="demo-api"} == 1')" 2
check "métrique http_requests_total présente" "$(query 'http_requests_total{job="demo-api"}')" 1
check "règles d'enregistrement évaluées (débit, erreurs, p95)" "$(query '{__name__=~"job:http_.*", job="demo-api"}')" 3
check "règles demo-api chargées dans vmalert" \
  "$(svc vmalert-vmks:8080 /api/v1/rules | jq '[.data.groups[] | select(.name | startswith("demo-api")) | .rules[]] | length')" 6
check "logs demo-api dans VictoriaLogs (5 dernières min)" \
  "$(svc vlsingle-vmks:9428 "/select/logsql/query?query=$(jq -rn '"_time:5m service:demo-api"|@uri')&limit=10" | grep -c . || true)" 1
check "logs demo-api portant un trace_id" \
  "$(svc vlsingle-vmks:9428 "/select/logsql/query?query=$(jq -rn '"_time:5m service:demo-api trace_id:*"|@uri')&limit=10" | grep -c . || true)" 1
check "traces demo-api dans VictoriaTraces" \
  "$(svc vtsingle-vmks:10428 "/select/jaeger/api/traces?service=demo-api&limit=5" | jq '.data | length')" 1
check "Alertmanager joignable (Watchdog actif)" \
  "$(svc vmalertmanager-vmks:9093 /api/v2/alerts | jq '[.[] | select(.labels.alertname == "Watchdog")] | length')" 1

[ "$failures" -eq 0 ] && echo "Chaîne d'observabilité complète." || { echo "$failures vérification(s) en échec."; exit 1; }
