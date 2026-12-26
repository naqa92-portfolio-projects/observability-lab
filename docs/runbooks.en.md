# Runbooks

Every demo-api alert points to the French version of this page through its `runbook_url` annotation.

## DemoApiDown

**What it means.** vmagent can no longer scrape any demo-api pod: the service is probably unavailable to users.

1. `kubectl -n demo get pods -l app=demo-api`: missing pods, `CrashLoopBackOff`, `Pending`?
2. `kubectl -n demo describe pod <pod>` then `kubectl -n demo logs <pod> --previous`: cause of the last stop (code 137 = OOM).
3. Pods `Running` but targets failing: `kubectl -n demo get endpoints demo-api` (empty = selector or readiness), then vmagent's targets page.
4. If the last deployment is the cause: `kubectl -n demo rollout undo deployment/demo-api`.

## DemoApiHighErrorRate

**What it means.** More than 5% of requests have been ending in `5xx` for a minute.

1. "demo-api — Golden Signals" dashboard: since when, on all pods or just one?
2. Logs: in Grafana Explore, VictoriaLogs, `service:demo-api level:ERROR` gives the error message and its `trace_id`.
3. Trace: open the `trace_id` in VictoriaTraces, the failing span carries the exception.
4. Fix or roll back; check that `job:http_requests_errors:ratio1m` goes back below 5%.

## DemoApiHighLatency

**What it means.** demo-api's p95 has been above 500 ms for a minute.

1. Dashboard: do latency and saturation (in-flight requests, CPU, memory) rise together? If so, the service is saturated: add replicas or resources.
2. Otherwise, slow traces in VictoriaTraces (`minDuration` at 500 ms): which span holds the time, database, computation, waiting?
3. Compare with the latest change (deployment, configuration, dependency).

## DemoApiOOMKilled

**What it means.** The kernel killed a demo-api container that exceeded its memory limit, less than ten minutes ago. Kubernetes restarted it, in-flight requests are lost.

1. Dashboard: does memory rise with traffic, or steadily since startup?
2. With traffic: raise `limits.memory` or add replicas.
3. Steadily: a leak. Compare with the latest deployment and roll back if it comes from there.
