# Journal de bord du binôme

**Binôme :** @nourelhoudaachour2 (Nour El Houda Achour), @Mohamed-Amine-Mrad (Mohamed Amine Mrad)
**Repo :** https://github.com/nourelhoudaachour2/mlops-cours-2026 (option A, repo commun)
**Dataset :** german-credit (fil rouge du cours)
**Extensions :** @nourelhoudaachour2 → ext/rag-projet (une seule extension pour le binôme, accord du professeur)

**Organisation :** le poste de Mohamed Amine n'a pas assez de ressources pour faire tourner le
socle. Avec l'accord du professeur, tous les labs tournent sur le poste de Nour : Nour
est pilote à chaque séance, Mohamed Amine est copilote (il suit, relit et fusionne les PR).
Ce journal a été complété le 2026-12-19 à partir de l'historique Git, des PR et des rapports de lab.

## S1 — 2026-10-18 — Lab 0 : setup

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** cluster kind, registry, SeaweedFS et MLflow installés ; smoke test MLflow ; capture de `make check-m0` (PR #1 et #2).
- **Bloqué / appris :** rien de bloquant ; on a appris à repartir du cluster avec `make up` et `make pf`.
- **Prochaine étape :** Lab 1, versionner les données avec DVC.

## S2 — 2026-10-26 — Lab 1 : DVC et MLflow

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** pipeline DVC (download, prepare, train, evaluate) avec remote S3, runs MLflow, grid search de 22 runs, promotion par alias, Feast (PR #3).
- **Bloqué / appris :** le remote DVC est propre à chaque cluster : sur un poste neuf, c'est `dvc repro` qui reconstruit les données, pas `dvc pull`.
- **Prochaine étape :** Lab 2, orchestrer le pipeline.

## S3 — 2026-10-27 — Lab 2 : Kubeflow Pipelines et Airflow

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** pipeline `scoring-pipeline` dans KFP, DAG Airflow et rapport de comparaison (PR #4).
- **Bloqué / appris :** comparaison limitée (petit dataset, Airflow en Docker Compose) ; Airflow est arrêté ensuite pour libérer la RAM.
- **Prochaine étape :** Lab 3, ajouter des gates de validation.

## S4 — 2026-10-30 — Lab 3 : validation des données et du modèle

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** contrat de données Great Expectations, détection de drift et gates dans le pipeline KFP (PR #5).
- **Bloqué / appris :** une gate qui échoue doit arrêter le pipeline avant l'entraînement, pas après.
- **Prochaine étape :** Lab 4, packager le modèle.

## S5 — 2026-11-07 — Lab 4 : packaging

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** export ONNX, API FastAPI, image Docker multi-stage et benchmark (PR #6, ouverte depuis le compte de Mohamed Amine et fusionnée par Nour).
- **Bloqué / appris :** l'image embarque le modèle ONNX et ses métadonnées : elle tourne sans MLflow.
- **Prochaine étape :** Lab 5, servir le modèle avec KServe.

## S6 — 2026-11-14 — Lab 5 : serving KServe

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** InferenceService `scoring-model`, autoscaling, canary 90/10 et test de charge Locust (PR #7).
- **Bloqué / appris :** le canary demande le mode Knative et une révision précédente à 100 %.
- **Prochaine étape :** Lab 6, CI/CD et GitOps.

## S7 — 2026-11-18 — Lab 6 : CI/CD/CT

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** CI GitHub Actions, Argo CD, déploiement par `git push`, ré-entraînement continu ; modèle champion v13 (PR #8, #9, #10, rapport #11 le 2026-11-19).
- **Bloqué / appris :** plusieurs échecs de CI à cause du formatage Ruff, corrigés avant la fusion.
- **Prochaine étape :** Lab 7, monitoring.

## S8 — 2026-12-16 — Lab 7 : monitoring

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** Prometheus, Grafana, Loki, alertes, drift Evidently, canary puis rollback automatique ; `make check-m7` 15/15 (PR #12, #13, #14).
- **Bloqué / appris :** l'image Grafana par défaut ne chargeait pas le dashboard : corrigé en fixant un tag compatible (PR #14).
- **Prochaine étape :** Lab 8, gouvernance.

## S9 — 2026-12-18 — Lab 8 : sécurité et gouvernance

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** Trivy (HIGH 63 → 17 avec l'image distroless), ModelScan, Fairlearn, SHAP, RBAC, External Secrets, model card ; `make check-m8` 29/29 (PR #15).
- **Bloqué / appris :** la CI a refusé une ligne trop longue (Ruff), corrigée ; German Credit montre de vrais écarts entre groupes.
- **Prochaine étape :** Lab 9, RAG.

## S10 — 2026-12-18 — Lab 9 : RAG et LLMOps

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** Ollama (qwen3.5:4b), Qdrant (1 454 chunks), golden set de 28 questions, Ragas, Phoenix, garde-fous ; check 17/17 (PR #16).
- **Bloqué / appris :** installation d'Ollama bloquée (zstd manquant) ; Ragas très lent avec un juge 4B, évalué sur 5 questions.
- **Prochaine étape :** choisir l'extension du Lab 10.

## S11 — 2026-12-19 — Lab 10 : extension rag-projet

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** extension déclarée (issue mlops-itbs-2026/mlops-cours-2026#8) ; 12 tentatives d'injection, ingestion de la doc du projet, runbook, gate Ragas sur runner auto-hébergé, ADR 0001 (PR #17 et #18).
- **Bloqué / appris :** la PR #17 a été fusionnée trop tôt, la suite est passée par la PR #18 ; un découpage à 200 caractères ne faisait pas échouer la gate, d'où l'ajout de `context_recall`.
- **Prochaine étape :** README du projet, ADR, dataset card, déploiement cloud, rapport et poster.

## S12 — 2026-12-19 — Lab 10 : livrables et page de démonstration

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** journal, dataset card et ADR 0002 complétés ; page de démonstration `/` (profils réels, décision, facteurs) et Swagger documenté servi par l'API (PR #19).
- **Bloqué / appris :** sans exemples, Swagger obligeait à taper du JSON sur un téléphone ; un champ vide était remplacé en silence par la médiane, désormais bloqué dans la page.
- **Prochaine étape :** déploiement cloud.

## S13 — 2026-12-20 — Lab 10 : déploiement cloud

- **Pilote / copilote :** @nourelhoudaachour2 / @Mohamed-Amine-Mrad
- **Fait :** coupon Google Cloud (50 $), alerte de budget à 5 $, image 2.1.21 copiée vers Artifact Registry et déployée sur Cloud Run ; `/health`, `/metadata`, `/docs` et `/predict` vérifiés, puis testés sur téléphone ; QR codes générés ; README du projet et ADR 0003.
- **Bloqué / appris :** Cloud Run ne lit pas GHCR, d'où la copie vers Artifact Registry ; un premier `docker push` a échoué sur une coupure réseau de Cloud Shell, réussi au second essai.
- **Prochaine étape :** tags `j0`, `j1`, `j2`, rapport, poster, pré-contrôle et tag `final`.
