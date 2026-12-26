# Runbooks

Chaque alerte de demo-api pointe ici par son annotation `runbook_url`.

## DemoApiDown

**Ce que ça veut dire.** vmagent n'arrive plus à scraper aucun pod demo-api : le service est sans doute indisponible pour les utilisateurs.

1. `kubectl -n demo get pods -l app=demo-api` : pods absents, `CrashLoopBackOff`, `Pending` ?
2. `kubectl -n demo describe pod <pod>` puis `kubectl -n demo logs <pod> --previous` : cause du dernier arrêt (code 137 = OOM).
3. Pods `Running` mais cibles en erreur : `kubectl -n demo get endpoints demo-api` (vide = selector ou readiness), puis la page des cibles de vmagent.
4. Dernier déploiement en cause : `kubectl -n demo rollout undo deployment/demo-api`.

## DemoApiHighErrorRate

**Ce que ça veut dire.** Plus de 5 % des requêtes finissent en `5xx` depuis une minute.

1. Dashboard « demo-api — Golden Signals » : depuis quand, sur tous les pods ou un seul ?
2. Logs : dans Grafana Explore, VictoriaLogs, `service:demo-api level:ERROR` donne le message d'erreur et son `trace_id`.
3. Trace : ouvrir le `trace_id` dans VictoriaTraces, le span en erreur porte l'exception.
4. Corriger ou revenir en arrière ; vérifier que `job:http_requests_errors:ratio1m` repasse sous 5 %.

## DemoApiHighLatency

**Ce que ça veut dire.** Le p95 de demo-api dépasse 500 ms depuis une minute.

1. Dashboard : latence et saturation (requêtes en cours, CPU, mémoire) montent-elles ensemble ? Si oui, le service sature : augmenter les réplicas ou les ressources.
2. Sinon, traces lentes dans VictoriaTraces (`minDuration` à 500 ms) : quel span porte le temps, base de données, calcul, attente ?
3. Rapprocher du dernier changement (déploiement, configuration, dépendance).

## DemoApiOOMKilled

**Ce que ça veut dire.** Le noyau a tué un conteneur demo-api qui dépassait sa limite mémoire, il y a moins de dix minutes. Kubernetes l'a relancé, les requêtes en cours sont perdues.

1. Dashboard : la mémoire monte-t-elle avec le trafic ou sans arrêt depuis le démarrage ?
2. Avec le trafic : relever `limits.memory` ou ajouter des réplicas.
3. Sans arrêt : fuite. Rapprocher du dernier déploiement et revenir en arrière si elle en vient.
