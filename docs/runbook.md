# Runbook d'exploitation — scoring-api

Chaque incident : symptôme, diagnostic, correction. Les alertes Prometheus ont leur propre
runbook dans `monitoring/runbooks.md`.

## Comment revenir au modèle précédent ? (rollback)

**Symptôme :** la nouvelle version (canary) dégrade les métriques ou renvoie des erreurs 5xx.

**Diagnostic :** `kubectl get isvc scoring-model -n scoring` (colonnes PREV et LATEST),
puis `uv run python monitoring/canary_analysis.py` pour la décision.

**Correction :** `uv run python -m pipelines.gitops rollback --push`. La commande remet le trafic
de la nouvelle révision à 0 % par un commit GitOps (Argo CD l'applique) et restaure l'alias
`@champion` dans MLflow. Si l'erreur touche toutes les révisions, on redéploie l'image
précédente par un commit : `uv run python -m pipelines.gitops deploy --env prod --tag <ancien-tag> --push`.

**Vérification :** `kubectl get isvc scoring-model -n scoring` montre la révision précédente à
100 %, et `/metadata` affiche la version attendue du modèle.
