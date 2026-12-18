# Model Card — `scoring-model` v13

Binôme : Nour El Houda Achour & Mohamed Amine Mrad  
Dataset : `german-credit` · Date : 18/12/2026  
Statut : Prototype pédagogique, non destiné à la production.

## 1. Détails du modèle

- **Nom / version** : scoring-model v13, alias champion dans MLflow.
- **Type** : Pipeline Scikit-learn avec prétraitement et régression logistique.
- **Sortie** : Classification binaire du risque de crédit. Classe positive : bad (mauvais payeur).
- **Seuil de décision** : 0.3182.
- **Artefacts** : model.skops, export ONNX et image Docker distroless.
- **Traçabilité** : DVC, MLflow et Git.
- **Run MLflow** : 820ec85e1424412ea18d81510e9554f4.
- **Model ID** : m-79ecd1713a8a4c209a4d730818d979d4.
- **Auteurs** : Nour El Houda Achour et Mohamed Amine Mrad.
- **Licence des données** : CC BY 4.0.
- **Référence** : Hofmann, H. (1994). Statlog German Credit Data. UCI Repository. https://doi.org/10.24432/C5NC77.

## 2. Usage prévu

- **Usage primaire** : Expérimentation et étude de la classification du risque de crédit.
- **Utilisateurs visés** : Étudiants, chercheurs et ingénieurs Machine Learning.
- **Usages interdits** :
  - Prendre automatiquement des décisions réelles d'octroi ou de refus de crédit.
  - Évaluer des demandes réelles sans validation humaine et réglementaire.
  - Utiliser le modèle pour l'assurance, le recrutement ou le logement.
  - Transposer directement le modèle à d'autres populations ou pays.
  - Utiliser les attributs sensibles pour discriminer des individus.

## 3. Facteurs

- **Attributs sensibles** : age, personal_status et foreign_worker.
- **Utilisation directe** : Oui, les trois attributs figurent parmi les variables utilisées par le modèle.
- **Proxies identifiés** :
  - Âge : AUC 0.77 ; housing, personal_status, employment.
  - Statut personnel : AUC 0.71 ; age, housing, employment.
  - Travailleur étranger : AUC 0.78 ; duration, property_magnitude, purpose.
- **Facteurs d'environnement** : Données historiques allemandes de 1973 à 1975. Leur représentativité dans le contexte actuel et pour d'autres populations n'est pas établie.

## 4. Métriques

### Performance globale (jeu de test, seuil 0.3182)

| Métrique | Résultat |
|---|---:|
| ROC-AUC | 0.8026 |
| Average Precision | 0.6242 |
| Recall | 86.67% |
| Precision | 44.44% |
| F1-score | 0.5876 |
| Accuracy | 63.50% |
| Taux de refus | 58.50% |
| Coût métier | 105 |
| Nombre de demandes testées | 200 |

Matrice de confusion : TN=75, FP=65, FN=8, TP=52.

Références naïves avec la matrice de coûts du dataset :
- Tout refuser : coût 140.
- Tout accepter : coût 300.

### Performance par groupe

#### age

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---|---|---|---|---|---|
| <25 | 39 | 49% | 69% [55% ; 83%] | 89% | 50% | 0.51 |
| >=25 | 161 | 25% | 56% [47% ; 63%] | 85% | 46% | 0.53 |

#### personal_status

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---|---|---|---|---|---|
| female div/dep/mar | 61 | 33% | 70% [57% ; 80%] | 95% | 59% | 0.48 |
| male div/sep | 9 | 33% | 67% [33% ; 100%] | 100% | 50% | 0.33 |
| male mar/wid | 12 | 25% | 58% [25% ; 88%] | 67% | 56% | 0.83 |
| male single | 118 | 29% | 52% [42% ; 60%] | 82% | 39% | 0.53 |

#### foreign_worker

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---|---|---|---|---|---|
| no | 6 | 17% | 33% [0% ; 84%] | 100% | 20% | 0.17 |
| yes | 194 | 30% | 59% [51% ; 66%] | 86% | 47% | 0.54 |


### Indicateurs d'équité

| Attribut | Écart de parité (refus) | Ratio de parité (refus) | Ratio d'acceptation (4/5) | Écart Equalized Odds |
|---|---:|---:|---:|---:|
| age | 0.133 | 0.807 | 0.698 | 0.042 |
| personal_status | 0.188 | 0.733 | 0.611 | 0.333 |
| foreign_worker | 0.259 | 0.562 | 0.611 | 0.274 |

## 5. Données d'évaluation

- **Taille du dataset complet** : 1000 observations.
- **Jeu d'entraînement** : 800 observations.
- **Jeu de test** : 200 observations.
- **Méthode de séparation** : découpage stratifié 80/20 selon la cible `credit_risk`, avec `random_state=42`.
- **Effectifs par groupe dans le jeu de test** :

- **age** : <25: 39, >=25: 161.
- **personal_status** : female div/dep/mar: 61, male div/sep: 9, male mar/wid: 12, male single: 118.
- **foreign_worker** : no: 6, yes: 194.

- **Limites statistiques** : certains groupes ont moins de 30 observations, notamment `male div/sep` (9), `male mar/wid` (12) et `foreign_worker=no` (6). Les intervalles de confiance sont larges et les comparaisons doivent être interprétées avec prudence.

## 6. Données d'entraînement

- **Source** : UCI Machine Learning Repository, Statlog (German Credit Data).
- **Période historique** : données allemandes de 1973 à 1975, publiées à l'UCI en 1994.
- **Taille** : 800 observations utilisées pour l'entraînement, issues d'un dataset de 1000 observations.
- **Licence** : CC BY 4.0.
- **Variables** : 20 caractéristiques explicatives, numériques et catégorielles.
- **Cible** : `credit_risk`, avec les classes `good` et `bad`.
- **Représentativité** : population historique allemande ; aucune garantie de représentativité pour les populations actuelles ou internationales.
- **Qualité des attributs sensibles** : les variables `age`, `personal_status` et `foreign_worker` sont disponibles, mais leur granularité et leur contexte historique limitent l'analyse de l'équité.
- **Limite** : les données ne permettent pas de garantir l'absence de biais historiques ou de variables proxy.

## 7. Analyse quantitative

### 7.1 Disparités observées

L'analyse du champion v13 révèle des disparités entre les groupes démographiques :

- **Âge** : taux de refus de 69 % chez les moins de 25 ans contre 56 % chez les 25 ans et plus.
- **Statut personnel** : taux de refus de 70 % pour le groupe female div/dep/mar contre 52 % pour male single.
- **Statut de travailleur étranger** : taux de refus de 59 % pour les travailleurs étrangers contre 33 % pour les autres.

Les trois attributs présentent un ratio d'acceptation inférieur à 0.8. Le groupe foreign_worker présente notamment un ratio de 0.611.

Ces résultats suggèrent des disparités potentiellement discriminatoires, sans démontrer à eux seuls une discrimination causale.

### 7.2 Comparaison des stratégies d'atténuation

Coût de référence du champion : 105.

| Attribut | Stratégie | Coût | Variation du coût | Écart DP |
|---|---|---:|---:|---:|
| age | Champion | 105 | 0 % | 0.133 |
| age | Sans attribut | 111 | +5.7 % | 0.154 |
| age | Threshold accuracy | 248 | +136.2 % | 0.040 |
| age | Threshold coût | 120 | +14.3 % | 0.013 |
| age | Exponentiated Gradient | 116 | +10.5 % | 0.065 |
| personal_status | Champion | 105 | 0 % | 0.188 |
| personal_status | Sans attribut | 119 | +13.3 % | 0.172 |
| personal_status | Threshold accuracy | 154 | +46.7 % | 0.199 |
| personal_status | Threshold coût | 100 | -4.8 % | 0.194 |
| personal_status | Exponentiated Gradient | 118 | +12.4 % | 0.140 |
| foreign_worker | Champion | 105 | 0 % | 0.259 |
| foreign_worker | Sans attribut | 107 | +1.9 % | 0.129 |
| foreign_worker | Threshold accuracy | 178 | +69.5 % | 0.034 |
| foreign_worker | Threshold coût | 103 | -1.9 % | 0.077 |
| foreign_worker | Exponentiated Gradient | 110 | +4.8 % | 0.144 |

Aucune stratégie ne résout simultanément toutes les disparités sans compromis sur le coût métier ou les autres indicateurs d'équité.

**Décision retenue :** conserver le champion v13 comme référence expérimentale, sans promouvoir automatiquement une stratégie de mitigation. Toute utilisation réelle nécessiterait une validation supplémentaire.

### 7.3 Explicabilité globale (SHAP)

L'analyse SHAP identifie les principales variables influençant les prédictions :

1. checking_status : 0.534
2. savings_status : 0.278
3. installment_commitment : 0.253
4. credit_history : 0.247
5. purpose : 0.230
6. personal_status : 0.229
7. other_payment_plans : 0.196
8. duration : 0.171
9. credit_amount : 0.142
10. own_telephone : 0.139

Rang des attributs sensibles :
- personal_status : 6e position.
- foreign_worker : 16e position.
- age : 17e position.

### 7.4 Explicabilité locale

Trois explications individuelles ont été générées :

- `reports/shap_waterfall_acceptation_nette.png` : cas d'acceptation nette.
- `reports/shap_waterfall_refus_net.png` : cas de refus net.
- `reports/shap_waterfall_cas_limite.png` : cas proche de la frontière de décision.

Ces visualisations illustrent la contribution des variables à chaque prédiction et permettent d'examiner les décisions individuelles.

## 8. Considérations éthiques

- **Biais historiques** : le dataset allemand de 1973-1975 peut refléter des inégalités sociales et économiques historiques.
- **Discrimination directe** : le modèle utilise directement l'âge, le statut personnel et le statut de travailleur étranger.
- **Discrimination indirecte** : des variables comme le logement, l'emploi et la durée du crédit peuvent agir comme proxies des caractéristiques sensibles.
- **Disparités observées** : les ratios d'acceptation sont inférieurs à 0.8 pour les trois attributs sensibles.
- **Coût social des erreurs** :
  - Faux négatif : accorder un crédit à un mauvais payeur (coût métier 5).
  - Faux positif : refuser un crédit à un bon payeur (coût métier 1).
  - Un refus injustifié peut limiter l'accès d'une personne au financement et renforcer les inégalités.
- **Principe éthique** : les performances économiques ne doivent pas primer sur l'équité, la transparence et les droits des personnes.

## 9. Mises en garde et recommandations

- Ne pas utiliser ce prototype pour prendre des décisions réelles de crédit.
- Ne pas automatiser les refus ou les acceptations sans intervention humaine appropriée.
- Ne pas considérer les résultats de fairness comme une preuve d'absence de discrimination.
- Ne pas généraliser les résultats à des populations ou périodes différentes sans validation.
- Constituer un dataset contemporain, représentatif et suffisamment équilibré.
- Réaliser des audits réguliers de biais et de performance par groupe.
- Étudier les variables proxy et les conséquences des stratégies de mitigation.
- Prévoir une explication compréhensible des décisions et un mécanisme de contestation.
- Mettre en place une surveillance du drift, une traçabilité et une gouvernance des modèles.
- Effectuer une validation juridique, éthique et de protection des données avant tout déploiement réel.

## 10. Sécurité de la chaîne

- **Image durcie** : image Docker `scoring-api:distroless`, Python 3.12,
  utilisateur non privilégié `65532:65532`, sans shell. Endpoint `/health` testé.
- **Trivy** : 63 vulnérabilités HIGH dans l'image de référence contre
  18 dans l'image distroless, aucune CRITICAL dans les deux rapports.
  Des vulnérabilités HIGH résiduelles nécessitent un suivi.
- **ModelScan** : détection d'une vulnérabilité CRITICAL dans le fichier
  de démonstration `malicious.pkl`. Aucun problème détecté dans le modèle ONNX.
- **Format du modèle** : modèle champion distribué au format SKOPS
  (`model.skops`), avec types de confiance contrôlés.
- **RBAC** : ServiceAccount `scoring-sa`, sans montage automatique de jeton.
  Autorisation limitée à la lecture du Secret `s3-credentials`.
  Tests : création de pods = no, liste des secrets = no, lecture du secret autorisé = yes.
- **Gestion des secrets** : External Secrets Operator v2.11.0,
  SecretStore `course-secrets` et ExternalSecret `s3-credentials`.
  Synchronisation et recréation automatique du secret vérifiées.
- **Limite** : les vulnérabilités HIGH restantes doivent être corrigées
  avant tout déploiement réel.

## 11. Cadre réglementaire

- **Usage pédagogique** : prototype universitaire, sans décision réelle
  concernant des demandeurs de crédit.
- **AI Act** : un système utilisé pour évaluer la solvabilité de personnes
  physiques ou établir leur score de crédit relève du haut risque,
  conformément à l'annexe III, point 5(b), du règlement (UE) 2024/1689,
  hors exception de détection de fraude.
- **Échéance** : le calendrier réglementaire applicable est détaillé
  dans `reports/compliance-ai-act.md`, notamment l'échéance du
  2 décembre 2027 retenue pour les systèmes de l'annexe III.
- **RGPD, article 22** : une décision exclusivement automatisée ayant
  des effets juridiques ou similaires importants exige les garanties
  applicables, notamment les possibilités d'intervention humaine,
  d'expression du point de vue et de contestation.
- **Limites** : le prototype ne dispose pas encore d'un mécanisme
  opérationnel de supervision humaine ni d'un processus de recours.
- **Conclusion réglementaire** : aucune conformité réglementaire
  complète ni autorisation de mise en production réelle n'est revendiquée.
  Les analyses et recommandations détaillées figurent dans
  `reports/compliance-ai-act.md`.

