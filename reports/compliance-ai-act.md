# Rapport de conformité — AI Act et RGPD — `scoring-model` v13

Binôme : Nour El Houda Achour et Mohamed Amine Mrad  
Date : 18/12/2026  
Système : scoring-api, KServe InferenceService `scoring-model`,
namespace `scoring`, modèle MLflow v13.

## 1. Classification du risque

### Usage pédagogique

Le système est un prototype développé dans un cadre universitaire.
Il utilise le dataset German Credit pour expérimenter la prédiction
du risque de crédit. Il ne prend aucune décision concernant de
véritables demandeurs et n'est pas utilisé pour accorder ou refuser
des crédits réels.

Dans ce périmètre pédagogique, les obligations spécifiques aux
systèmes à haut risque ne sont pas déclenchées par le seul exercice.

### Usage réel envisagé

Selon l'annexe III, point 5(b), du règlement (UE) 2024/1689,
un système destiné à évaluer la solvabilité de personnes physiques
ou à établir leur score de crédit est classé à haut risque,
sauf lorsqu'il est destiné à détecter les fraudes financières.

Le modèle `scoring-model`, s'il était utilisé dans ce contexte,
relèverait donc de cette catégorie.

### Calendrier réglementaire au 18 décembre 2026

- Interdictions de certaines pratiques : applicables depuis le
  2 février 2025.
- Règles générales de l'AI Act : applicables depuis le
  2 août 2026, sous réserve des dispositions échelonnées.
- Systèmes à haut risque de l'annexe III : application prévue
  à partir du 2 décembre 2027, conformément au règlement
  (UE) 2026/1744 (Digital Omnibus on AI).
- RGPD, notamment article 22 : déjà applicable.
- Directive (UE) 2023/2225 sur le crédit aux consommateurs :
  application à partir du 20 novembre 2026, sous réserve de
  sa transposition nationale.

## 2. Checklist AI Act

| Obligation | Réponse du projet | Preuve |
|---|---|---|
| Gestion des risques (art. 9) | Analyse des risques de biais, des erreurs et des vulnérabilités. Gestion formelle encore incomplète. | fairness_baseline.json, fairness_mitigated.json |
| Données et gouvernance (art. 10) | Source, caractéristiques, cible et attributs sensibles documentés. Limites historiques identifiées. | dataset.yaml |
| Documentation technique (art. 11) | Documentation du modèle, version, seuil, métriques et traçabilité. | model-card/model-card.md |
| Journalisation (art. 12) | Collecte des prédictions et surveillance technique mises en place. Conservation réglementaire non démontrée. | Loki, rapports du Lab 7 |
| Transparence (art. 13) | Explications globales et locales des prédictions avec SHAP. Information des utilisateurs réels non implémentée. | shap_summary_bar.png, explanations_local.md |
| Contrôle humain (art. 14) | Non implémenté dans ce prototype. Une validation humaine serait nécessaire avant toute décision réelle. | Limitation documentée |
| Exactitude, robustesse et cybersécurité (art. 15) | Évaluation des performances, scan Trivy, ModelScan, image distroless, RBAC et External Secrets. | rapports Trivy, ModelScan et manifests Kubernetes |

## 3. Preuves produites

### Équité et performance

- `reports/fairness_baseline.json` : analyse initiale des disparités.
- `reports/fairness_mitigated.json` : comparaison des stratégies
  d'atténuation.
- `reports/fairness_tables.md` : tableaux détaillés par groupe.
- `reports/metrics_champion_v13.json` : métriques du champion v13.
- `reports/fairness_baseline.txt` : résultats détaillés de l'audit.

Les ratios d'acceptation observés sont :
- Âge : 0.698.
- Statut personnel : 0.611.
- Travailleur étranger : 0.611.

Ces trois ratios sont inférieurs au seuil indicatif de 0.8
de la règle des quatre cinquièmes.

### Explicabilité

- `reports/shap_summary_bar.png` : importance globale.
- `reports/shap_beeswarm.png` : distribution des contributions.
- `reports/shap_waterfall_*.png` : trois explications locales.
- `reports/explanations_local.md` : interprétation des décisions.

### Sécurité

- `reports/trivy_critical.txt` : analyse de sécurité de référence.
- `reports/trivy_distroless.txt` : analyse de l'image durcie.
- `reports/modelscan_pickle.txt` : détection d'un pickle malveillant.
- `reports/modelscan_onnx.txt` : résultats du scan ONNX.
- `packaging/Dockerfile.distroless` : image durcie sans shell,
  exécutée avec un utilisateur non privilégié.
- `k8s/rbac-scoring.yaml` : permissions minimales du ServiceAccount.
- `k8s/mlflow-creds-source.yaml` : configuration External Secrets.
- `k8s/overlays/prod/kustomization.yaml` : configuration GitOps.

### Documentation

- `model-card/model-card.md` : Model Card en 11 sections.
- `governance/fairness_analysis.py` : audit d'équité.
- `governance/fairness_mitigation.py` : stratégies d'atténuation.
- `governance/explain.py` : explicabilité SHAP.

## 4. Écarts identifiés

Malgré les résultats obtenus, plusieurs limites persistent.

1. **Données historiques** : German Credit repose sur des données
   allemandes de 1973 à 1975. Leur représentativité actuelle
   n'est pas établie.

2. **Petits groupes statistiques** : certains groupes sont
   insuffisamment représentés, notamment `foreign_worker=no`
   (6 observations), `male div/sep` (9) et `male mar/wid` (12).
   Les estimations correspondantes sont peu fiables.

3. **Disparités d'équité** : les trois attributs sensibles
   présentent un ratio d'acceptation inférieur à 0.8.

4. **Variables proxy** : des variables non sensibles permettent
   de retrouver indirectement certaines caractéristiques sensibles.

5. **Supervision humaine** : aucun mécanisme opérationnel de
   validation humaine, de contestation ou de recours n'est intégré.

6. **Gouvernance** : aucun comité d'éthique, audit indépendant
   ou processus formel de gestion des risques n'a été démontré.

7. **Conservation** : les durées réglementaires de conservation
   de la documentation et des journaux ne sont pas démontrées.

8. **Sécurité résiduelle** : le scan Trivy de l'image distroless
   indique encore 17 vulnérabilités HIGH et aucune CRITICAL.
   Le résultat doit donc faire l'objet d'un suivi.

9. **ModelScan** : le fichier de démonstration malveillant a été
   détecté. Le résultat ONNX ne constitue pas une garantie
   générale d'absence de vulnérabilité.

Ces résultats ne permettent pas de conclure que le système
est prêt pour une utilisation réelle dans le secteur bancaire.

## 5. Recommandations

Avant tout déploiement réel, les mesures suivantes seraient nécessaires :

- Constituer un jeu de données contemporain, représentatif et
  suffisamment équilibré.
- Réaliser une analyse d'impact relative à la protection des
  données (AIPD), conformément à l'article 35 du RGPD lorsque requise.
- Effectuer l'analyse d'impact sur les droits fondamentaux
  prévue à l'article 27 de l'AI Act lorsque applicable.
- Mettre en place une supervision humaine effective et un
  mécanisme de contestation des décisions.
- Informer clairement les personnes concernées sur l'utilisation
  du système et les conséquences des décisions automatisées.
- Réaliser des audits indépendants et périodiques de l'équité.
- Réduire les vulnérabilités résiduelles et maintenir les
  composants logiciels à jour.
- Définir une politique de conservation et de traçabilité des
  journaux et de la documentation technique.
- Mettre en place une gouvernance formelle des modèles, des
  données et des changements de version.
- Vérifier les obligations d'enregistrement, d'évaluation de
  conformité et de documentation applicables avant mise en service.

### Conclusion

Le Lab 8 démontre la mise en place d'une démarche de gouvernance
ML intégrant l'équité, l'explicabilité, la sécurité et la conformité.

Cependant, les disparités mesurées, les limites du dataset et
l'absence de supervision humaine empêchent de considérer ce
prototype comme un système prêt pour une utilisation réelle
dans l'évaluation de la solvabilité.

## Sources

1. Règlement (UE) 2024/1689 — Artificial Intelligence Act :
   https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng

2. Règlement (UE) 2026/1744 — Digital Omnibus on AI :
   https://eur-lex.europa.eu/eli/reg/2026/1744/oj/eng

3. Règlement (UE) 2016/679 — RGPD, notamment articles 22 et 35 :
   https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng

4. Directive (UE) 2023/2225 — Crédit aux consommateurs,
   notamment article 18 :
   https://eur-lex.europa.eu/eli/dir/2023/2225/oj/eng

5. Commission européenne — Navigating the AI Act :
   https://digital-strategy.ec.europa.eu/en/faqs/navigating-ai-act

Rapport réalisé à des fins pédagogiques. Il ne constitue pas
un avis juridique ni une certification de conformité.
