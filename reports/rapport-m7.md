# Rapport — Lab 7 : monitoring du modèle de scoring

**Étudiante : Nour El Houda Achour**  
**Date : 16 décembre 2026**

## 1. Architecture déployée

L'architecture permet de surveiller les performances techniques,
le comportement du modèle et la dérive des données en production.

```text
API Scoring (KServe / Knative)
    |
    +-- /metrics --> PodMonitor --> Prometheus
    |                                  |
    |                                  +--> Grafana
    |                                  |
    |                                  +--> Alertmanager --> Slack/Webhook
    |
    +-- Logs JSON --> Alloy --> Loki --> Grafana
                                |
                                v
                        CronJob Evidently
                        /              \
                  Référence DVC       Pushgateway
                       (S3)                |
                                            v
                                       Prometheus

Evidently --> Webhook CT --> Kubeflow Pipelines --> MLflow

GitHub --> Argo CD --> KServe
```

## 2. Instrumentation et dashboard

| Métrique | Type | Labels métier | Objectif |
|---|---|---|---|
| http_requests_total | Counter | method, handler, code | Mesurer le trafic et les erreurs HTTP |
| ml_inference_latency_seconds | Histogram | Aucun | Mesurer la latence P95 et P99 |
| ml_predictions_total | Counter | model, version, outcome | Suivre les décisions du modèle |
| ml_prediction_score | Histogram | Aucun | Surveiller la distribution des scores |
| ml_predictions_by_group_total | Counter | attribute, group, outcome | Comparer les décisions par groupe sensible |
| ml_model_info | Info | model, model_version, api_version, threshold | Identifier la version servie |

Les tests d'instrumentation ont été validés : 13 tests réussis.

Le dashboard scoring-overview rassemble les indicateurs SLO,
les métriques métier, le drift, l'infrastructure et les logs.

### Trafic normal

- Débit proche de 20 requêtes/seconde.
- Latence P95 proche de 4,75 ms.
- Taux de succès : 100 %.
- Taux de décisions défavorables : environ 58,7 %.
- Aucune variable en dérive lors du premier calcul Evidently.

![Dashboard normal](m7/dashboard-normal.webp)

### Trafic avec drift

Le trafic dérivé a été généré en modifiant les variables age
et credit_amount.

![Dashboard avec drift](m7/dashboard-drift.webp)

## 3. Alertes

| Alerte | Condition PromQL | Sévérité | Runbook |
|---|---|---|---|
| ScoringHighLatency | `scoring:latency_p95:5m{namespace="scoring"} > 0.2` | warning | [Runbook](../monitoring/runbooks.md#scoringhighlatency) |
| ScoringErrorBudgetBurn | Ratio d'erreurs supérieur à `14.4 * 0.005` sur 1h et 5m, ou `6 * 0.005` sur 6h et 30m | critical | [Runbook](../monitoring/runbooks.md#scoringerrorbudgetburn) |
| ScoringDataDrift | `(ml_drift_detected{model="scoring-model"} == 1) * on (model) group_left () ml_drift_share{model="scoring-model"}` | warning | [Runbook](../monitoring/runbooks.md#scoringdatadrift) |
| ScoringPositiveRateShift | Écart absolu entre le taux de décisions positives sur 5m et 6h supérieur à 0.10, avec trafic supérieur à 0.1 req/s | warning | [Runbook](../monitoring/runbooks.md#scoringpositiverateshift) |
| ScoringNoReplicaAvailable | `(sum(kube_deployment_status_replicas_available{namespace="scoring",deployment=~"scoring-model-predictor-.*"}) or vector(0)) < 1` | critical | [Runbook](../monitoring/runbooks.md#scoringnoreplicaavailable) |
| ScoringDriftJobStale | `time() - max(push_time_seconds{job="scoring-drift"}) > 2700` | warning | [Runbook](../monitoring/runbooks.md#scoringdriftjobstale) |

Les expressions PromQL complètes sont versionnées dans
[scoring-alerts.yaml](../monitoring/scoring-alerts.yaml).

Le burn rate permet de mesurer la vitesse de consommation du
budget d'erreur du SLO. Les différentes fenêtres permettent
de détecter les incidents rapides et les dégradations prolongées,
tout en réduisant les alertes liées aux pics temporaires.

Alertmanager a été configuré avec deux destinations selon
la sévérité. Une notification de test ScoringTestSlack a été
reçue sur webhook.site.

## 4. Démo drift → alerte → ré-entraînement

Le CronJob scoring-drift s'exécute toutes les 15 minutes.
Il compare les demandes collectées dans Loki aux 800 lignes
du jeu de référence stocké dans S3 et versionné par DVC.

Le seuil PSI utilisé est 0,25.

| Horodatage approximatif | Événement |
|---|---|
| 16/12/2026 16:10 | Situation normale : 1528 demandes, 0/20 variables en dérive |
| 16/12/2026 17:20 | Début du trafic dérivé : age x 0,6 et credit_amount x 2,5 |
| 16/12/2026 17:26 | PSI age = 0,471 ; 1 variable en dérive |
| 16/12/2026 17:30 | PSI age = 0,558 |
| 16/12/2026 17:33 | PSI age = 0,643 ; credit_amount = 0,227 |
| 16/12/2026 17:36 | Alerte ScoringDataDrift en état FIRING |
| 16/12/2026 17:43 | Drift : age = 0,901 et credit_amount = 0,299 ; lancement CT |
| 16/12/2026 17:47 | Pipeline Kubeflow terminé avec succès |

Le pipeline de ré-entraînement lancé automatiquement possède
l'identifiant suivant :

04a7a59f-d4fe-4c3b-bb65-7c6e090b7b86

Le pipeline a exécuté l'ingestion, la validation des données,
la préparation des features, l'entraînement, l'évaluation,
l'enregistrement du challenger et le contrôle de promotion.

Aucun nouveau champion n'a été promu. Le modèle champion v13
a été conservé.

La réception du webhook de test est confirmée. La réception
de la notification spécifique ScoringDataDrift reste à confirmer.

## 5. Analyse du canary

### Canary à 10 %

Révision stable : scoring-model-predictor-00008.
Révision canary : scoring-model-predictor-00009.

| Garde-fou | Résultat | État |
|---|---|---|
| Observabilité | up = 1 | PASS |
| Volume | 3177 stable / 353 canary | PASS |
| Erreurs HTTP 5xx | 0 % | PASS |
| Latence P95 | 4,8 ms | PASS |
| PSI des scores | 0,086 | PASS |
| Écart des décisions | -2,4 points | PASS |

Décision : CONTINUE vers 50 %.
Commit : 63c6a6b.

### Canary à 50 %

| Garde-fou | Résultat | État |
|---|---|---|
| Observabilité | up = 1 | PASS |
| Volume | 1174 stable / 1222 canary | PASS |
| Erreurs HTTP 5xx | 0 % | PASS |
| Latence P95 | 4,8 ms | PASS |
| PSI des scores | 0,068 | PASS |
| Écart des décisions | +4,3 points | PASS |

Décision : PROMOTE vers 100 %.

Commande appliquée :

    uv run python -m pipelines.gitops promote --push

Commit : 1d6e267.

### Test du rollback automatique

Une ancienne image non instrumentée, version 2.0.0,
a été déployée à 10 % du trafic.

Révision canary : scoring-model-predictor-00010.

Le contrôle d'observabilité a échoué : up = 0.
Les autres métriques du canary étaient indisponibles.

Décision automatique : ROLLBACK.

Commande appliquée :

    uv run python -m pipelines.gitops rollback --push

Commit : 33aaf21.

Le champion v13 a été conservé.

Le rapport détaillé est disponible dans
[canary-analysis.md](m7/canary-analysis.md).

### État final

| Indicateur | Valeur |
|---|---|
| InferenceService | scoring-model |
| READY | True |
| Trafic latest | 100 % |
| Révision active | scoring-model-predictor-00011 |
| Version API redéployée | 2.1.13 |
| Modèle champion | v13 |
| Commit de restauration | 8387ec6 |

Pour réaliser le test canary, un nouveau tag de la même image
instrumentée a été utilisé. Ce test valide le mécanisme de
déploiement progressif, et non la supériorité d'un nouveau modèle.

## 6. Améliorations à prévoir

- Automatiser l'analyse canary à chaque palier du déploiement.
- Adapter les seuils de drift à l'historique des données.
- Intégrer les labels réels retardés pour mesurer la performance
  effective du modèle en production.
- Optimiser les ressources et la rétention des métriques et logs.
- Renforcer la surveillance de l'équité entre les groupes sensibles.

### Conclusion

Le Lab 7 a permis de mettre en place une chaîne d'observabilité
complète du service de scoring, comprenant le monitoring,
les logs, la détection du drift, les alertes, le déclenchement
du ré-entraînement et la gestion des déploiements canary.

La promotion et le rollback automatiques ont été démontrés.
Le service a été restauré à 100 % sur la version instrumentée.
