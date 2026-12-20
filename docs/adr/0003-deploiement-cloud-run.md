# ADR-0003 — Déployer l'API de scoring sur Google Cloud Run

- **Statut :** accepté
- **Date :** 2026-12-20
- **Auteur(s) :** @nourelhoudaachour2
- **Relu par :** @Mohamed-Amine-Mrad
- **Périmètre :** socle (déploiement cloud, Lab 10)
- **Liens :** README, section « Projet en ligne » ; image `scoring-api:2.1.21` (CI, PR #19)

## Contexte

Le projet doit être accessible publiquement en HTTPS (`/health`, `/predict`, `/docs`,
`/metadata` avec la version `@champion`) du tag `final` jusqu'à la publication des notes. Notre
crédit est un coupon éducation Google Cloud de 50 $. Le reste du socle (Kubernetes, MLflow,
Kubeflow, monitoring, RAG) reste sur le poste du binôme : seule l'API est exposée.

## Options envisagées

| Option | Avantages | Inconvénients |
|---|---|---|
| Google Cloud Run | Couvert par notre coupon, HTTPS fourni, éteint sans trafic, déploie notre image telle quelle | Démarrage à froid au premier appel ; ne lit pas GHCR directement |
| Azure Container Apps | Offre étudiants sans carte bancaire | Pas de crédit Azure disponible pour le binôme |
| GKE avec KServe | Reprend le socle Kubernetes et le canary | Cluster facturé en continu, hors budget |

## Décision

Nous déployons l'image construite par la CI sur Cloud Run (`europe-west1`), copiée de GHCR vers
Artifact Registry. Le service a 1 vCPU, 1 Gio, de 0 à 1 instance, un accès public, et la
variable `PROJECT_URL` pointe vers le repo. Une alerte de budget de 5 $ par mois prévient toute
dérive, sans plafond qui couperait le service avant la publication des notes.

## Conséquences

- **Positives :** coût quasi nul, URL HTTPS stable, même image qu'en local (digest identique).
- **Négatives / dette acceptée :** déploiement manuel depuis Cloud Shell, pas encore par la CI ;
  premier appel plus lent après une période sans trafic ; pas de monitoring Prometheus côté cloud
  (journaux de Cloud Run uniquement).
- **Vérification :** `/health` renvoie `ok`, `/metadata` affiche v13 `champion`, `/docs` répond
  200, et `/predict` donne 88,4 % sur le profil risqué, comme en local (2026-12-20).
