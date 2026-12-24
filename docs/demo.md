# Panne volontairement provoquée en lab

Cet exercice provoque volontairement deux pannes dans un cluster Kubernetes local pour vérifier la détection, le diagnostic et le retour à la normale.

## 1. Provoquer la panne

```bash
devbox run -- task chaos:both
```

J’ai ajouté 800 ms à `db.select order` et une probabilité d’échec de 20 % à `payment.authorize`. La tâche `chaos:both` règle les deux paramètres sur chaque réplique. Enchaîner `chaos:latency` puis `chaos:errors` remet la latence à zéro.

## 2. Détection : le dashboard

![Dashboard Golden Signals](img/dashboard-golden-signals.png)

En une minute, les quatre golden signals racontent l'incident :

- **Erreurs** : la part de 5xx passe de 0 à environ 20 %, au-dessus du seuil de 5 %.
- **Latence** : le p95 passe d'environ 50 ms à près d'une seconde, au-dessus du seuil de 500 ms.
- **Trafic** : le débit chute ; le générateur de charge attend chaque réponse, une API plus lente sert donc moins de requêtes.
- **Saturation** : CPU et mémoire restent stables. Avant d’ajouter des répliques, j’ai vérifié le temps passé dans chaque opération.

Le dernier panneau montre ce qui a été injecté : en vrai, ce serait la ligne des déploiements.

## 3. Alerte : Alertmanager

![Alertmanager](img/alertmanager.png)

Après une minute au-dessus du seuil (`for: 1m`), vmalert déclenche les deux alertes. Alertmanager les route selon leur sévérité : l'erreur critique vers `oncall`, la latence vers `team`. Les notifications arrivent dans `alert-sink` :

```json
{"msg": "alert received", "receiver": "oncall", "status": "firing", "alertname": "DemoApiHighErrorRate", "severity": "critical", "summary": "18.64% des requêtes de demo-api en erreur 5xx"}
{"msg": "alert received", "receiver": "team", "status": "firing", "alertname": "DemoApiHighLatency", "severity": "warning", "summary": "p95 de demo-api à 975ms"}
```

## 4. Diagnostic : du log à la trace

![Logs d'erreur dans VictoriaLogs](img/logs.png)

Le runbook de l'alerte mène aux logs : `service:demo-api level:ERROR` dans VictoriaLogs donne le message (`payment backend unavailable`) et, pour chaque requête, son `trace_id`.

![Trace en erreur dans VictoriaTraces](img/trace.png)

Le `trace_id` ouvre la trace. Elle localise les deux pannes : 829 ms sur 840 dans `db.select order` (la latence), et l'exception sur `payment.authorize` (l'erreur). Depuis la trace, « Related logs » revient aux logs de la même requête.

## 5. Retour à la normale

La trace montrait deux pannes injectées distinctes. J’ai retiré les deux injections sans redémarrer l’API pour continuer à observer les mêmes répliques. J’ai relu les notifications après le renouvellement de la fenêtre de mesure et la réévaluation des alertes.

```bash
devbox run -- task chaos:reset
devbox run -- task alerts
```

Au rejeu, `alert-sink` a enregistré ces transitions. Le résumé peut encore afficher la dernière valeur au-dessus du seuil. C’est le champ `status` qui confirme la résolution.

```text
DemoApiHighLatency    team    firing → resolved
DemoApiHighErrorRate  oncall  firing → resolved
```
