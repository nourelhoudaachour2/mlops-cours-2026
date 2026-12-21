# Scoring de crédit — binôme Nour El Houda Achour & Mohamed Amine Mrad

Une banque veut automatiser l'accord de crédits à la consommation : notre système MLOps entraîne,
valide, sert et surveille un modèle qui estime le risque de défaut d'une demande (German Credit),
avec un seuil fixé par le coût des erreurs. Le modèle en production (v13) atteint une ROC AUC de
0,80 et un coût métier de 105, contre 140 en refusant tout.

## Organisation du binôme

Option A (repo commun) : https://github.com/nourelhoudaachour2/mlops-cours-2026

Le poste de Mohamed Amine n'a pas assez de ressources pour faire tourner le socle. Avec l'accord
du professeur, tout le socle tourne sur le poste de Nour (pilote à chaque séance), Mohamed Amine
est copilote et relit puis fusionne les PR, et le binôme réalise une seule extension
(issue mlops-itbs-2026/mlops-cours-2026#8). Le détail est dans le [journal](docs/journal.md).

## Projet en ligne

- **URL :** https://scoring-api-878573741859.europe-west1.run.app
  - `/` : page de démonstration (profils réels, décision et facteurs, lien vers Swagger)
  - `/docs` : Swagger, pour envoyer une prédiction depuis un téléphone
  - `/health`, `/metadata` (modèle `scoring-model` v13, alias `champion`), `/predict`
- **Fournisseur :** Google Cloud, service **Cloud Run** (région `europe-west1`), image dans
  Artifact Registry. Choix argumenté dans l'[ADR 0003](docs/adr/0003-deploiement-cloud-run.md).
- **Coût :** 1 vCPU, 1 Gio, de 0 à 1 instance (éteint sans trafic) ; crédit éducation de
  50 $ et alerte de budget à 5 $ par mois.
- **QR code du poster :** il ouvre la page de démonstration `/`, qui mène à `/docs` en un clic.

Procédure de déploiement (Cloud Shell, projet `mlops-scoring`). L'image est celle que la CI
publie sur GHCR à chaque fusion dans `main` (tag `2.1.<numéro du run>`) :

```bash
gcloud config set project mlops-scoring
gcloud services enable run.googleapis.com artifactregistry.googleapis.com
gcloud artifacts repositories create scoring --repository-format=docker --location=europe-west1
SRC=ghcr.io/nourelhoudaachour2/mlops-cours-2026/scoring-api:2.1.21
DST=europe-west1-docker.pkg.dev/mlops-scoring/scoring/scoring-api:2.1.21
gcloud auth configure-docker europe-west1-docker.pkg.dev --quiet
docker pull $SRC && docker tag $SRC $DST && docker push $DST
gcloud run deploy scoring-api --image=$DST --region=europe-west1 --port=8000 \
  --cpu=1 --memory=1Gi --min-instances=0 --max-instances=1 --allow-unauthenticated \
  --set-env-vars=PROJECT_URL=https://github.com/nourelhoudaachour2/mlops-cours-2026
```

Mise à jour du modèle : un nouveau champion produit une nouvelle image par la CI (après
`uv run python packaging/make_form_data.py` pour régénérer les exemples de la page) ; on
relance les trois dernières commandes avec le nouveau tag. Vérification :
`curl -s <URL>/metadata` affiche la version servie.

## Démarrage rapide

```bash
git clone git@github.com:nourelhoudaachour2/mlops-cours-2026.git && cd mlops-cours-2026
cp .env.example .env && make up && make pf
uv sync && dvc repro && dvc push
make kfp && make kfp-ui && uv run python -m pipelines.scoring_pipeline   # compile le pipeline KFP
uv run python packaging/sample_request.py > /tmp/request.json
curl -s -X POST https://scoring-api-878573741859.europe-west1.run.app/predict \
  -H "Content-Type: application/json" -d @/tmp/request.json
```

Le déploiement local passe par GitOps : la CI construit l'image, met à jour
`k8s/overlays/staging`, et Argo CD l'applique (`make kserve`, `make argocd`).

## Cas d'usage

Accorder ou refuser un crédit à la consommation. Accorder un crédit à un mauvais payeur coûte 5,
refuser un bon payeur coûte 1 (`dataset.yaml`) : le seuil de décision n'est donc pas 0,5 mais
0,3182 ([ADR 0002](docs/adr/0002-seuil-de-decision-cout-metier.md)). Le modèle aide un
conseiller ; il ne décide pas seul.

## Données

German Credit (Statlog, UCI, licence CC BY 4.0) : 1 000 demandes de 1973-1975, 20 variables
(7 numériques, 13 catégorielles), 30 % de mauvais payeurs. Attributs sensibles analysés : âge,
statut personnel, travailleur étranger. Les données sont versionnées avec DVC et décrites par
`dataset.yaml` et la [dataset card](docs/dataset-card.md).

## Architecture

```
dataset.yaml ─► DVC (SeaweedFS S3) ─► Kubeflow Pipelines : validate (Great Expectations)
   → features → train → evaluate → gate → register (MLflow, alias champion)
        │
        ▼
 export ONNX ─► image FastAPI (CI GitHub Actions, GHCR) ─► Argo CD ─► KServe (canary)
        │                                                     │
        └────────────► Google Cloud Run (API publique)       ▼
                                          Prometheus, Grafana, Loki, Evidently (drift)
                                          → alertes → rollback / ré-entraînement (CT)
```

Décisions : [ADR 0001](docs/adr/0001-rag-projet-modele-llm.md) (LLM de l'assistant RAG),
[ADR 0002](docs/adr/0002-seuil-de-decision-cout-metier.md) (seuil de décision),
[ADR 0003](docs/adr/0003-deploiement-cloud-run.md) (déploiement cloud).
Exploitation : [runbook](docs/runbook.md).

## Modèle et résultats

Régression logistique (scikit-learn) servie en ONNX, `scoring-model` v13, alias `champion`.
Sur le jeu de test (200 demandes, seuil 0,3182) : ROC AUC 0,8026, rappel 86,7 %, précision
44,4 %, taux de refus 58,5 %, **coût métier 105** (140 en refusant tout, 300 en acceptant tout).
Équité, explications SHAP et limites : [model card](model-card/model-card.md).

## Extensions

| Étudiant | Extension | Livraison |
|---|---|---|
| Nour El Houda Achour (binôme, dérogation) | `rag-projet` ★★★ : assistant RAG sur la documentation du projet, 12 tentatives d'injection testées, gate Ragas en CI sur un runner auto-hébergé, régression volontaire détectée | PR #17 et #18 |

## Équipe

- Nour El Houda Achour, [@nourelhoudaachour2](https://github.com/nourelhoudaachour2)
- Mohamed Amine Mrad, [@Mohamed-Amine-Mrad](https://github.com/Mohamed-Amine-Mrad)

## Démo

- Projet en ligne : https://scoring-api-878573741859.europe-west1.run.app (QR code du poster)
- Vidéo de démonstration : https://www.youtube.com/watch?v=dZLpDmSWGWA

## Livrables

- Rapport technique : [docs/rapport.pdf](docs/rapport.pdf)
- Poster A1 : [docs/poster.pdf](docs/poster.pdf)
- Journal de bord : [docs/journal.md](docs/journal.md)
- QR codes : [projet en ligne](docs/qr-projet.png), [repo](docs/qr-repo.png)
- Énoncés des labs du cours : [labs/](labs/)
