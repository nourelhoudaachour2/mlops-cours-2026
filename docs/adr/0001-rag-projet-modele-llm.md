# ADR-0001 — Retenir qwen3.5:4b via Ollama comme LLM de l'assistant RAG

- **Statut :** accepté
- **Date :** 2026-12-19
- **Auteur(s) :** @nourelhoudaachour2
- **Relu par :** @Mohamed-Amine-Mrad
- **Périmètre :** extension ext/rag-projet
- **Liens :** issue mlops-itbs-2026/mlops-cours-2026#8, PR #17 et suivante, Lab 9 (rag/RAPPORT.md)

## Contexte

L'assistant RAG doit tourner sur un seul poste (WSL2, 15 Go visibles, RTX 3050 de 4 Go,
insuffisante pour vLLM), sans coût cloud, et servir aussi de juge Ragas pour la gate de la CI.
Les runners GitHub hébergés ne peuvent pas faire tourner un LLM local.

## Options envisagées

| Option | Avantages | Inconvénients |
|---|---|---|
| qwen3.5:4b via Ollama + runner auto-hébergé | Gratuit, local, déjà validé au Lab 9 | Évaluation lente, poste allumé pendant la CI |
| Modèle plus petit (1-2B) | Plus rapide, moins de mémoire | Réponses et jugements Ragas moins fiables |
| API LLM externe | Rapide, CI GitHub possible | Coût, secret à gérer, non reproductible hors ligne |

## Décision

Nous utilisons qwen3.5:4b servi par Ollama, évalué par une gate Ragas sur un runner auto-hébergé.
Mesure (`ollama ps`, 2026-12-19) : 3,2 Go chargés, répartis 44 % CPU / 56 % GPU, contexte 4096.
La gate sur 10 questions dure 19 minutes en CI (faithfulness 0,725, answer_relevancy 0,538,
context_recall 0,50). Seuils versionnés dans `rag/gate_config.yaml` : 0,60 / 0,45 / 0,40.

## Conséquences

- **Positives :** aucun coût, données locales, réutilisation du Lab 9.
- **Négatives / dette acceptée :** la CI RAG exige le poste allumé ; gate limitée à 10 questions
  sur 31 ; juge 4B bruité (une réponse juste notée 0) ; embeddings anglais (bge-small-en)
  moins bons sur les questions en français.
- **Vérification :** `rag/reports/gate_regression.md` : un découpage 50/0 fait chuter
  context_recall de 0,667 à 0,0 et la gate échoue.
