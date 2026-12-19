# ADR-0001 — Retenir qwen3.5:4b via Ollama comme LLM de l'assistant RAG

- **Statut :** proposé
- **Date :** 2026-12-19
- **Auteur(s) :** @nourelhoudaachour2
- **Relu par :** @Mohamed-Amine-Mrad
- **Périmètre :** extension ext/rag-projet
- **Liens :** issue mlops-itbs-2026/mlops-cours-2026#8, Lab 9 (rag/RAPPORT.md)

## Contexte

L'assistant RAG doit tourner sur un seul poste (WSL2, 16 Go alloués, RTX 3050 4 Go insuffisante
pour vLLM), sans coût cloud, et servir aussi de juge Ragas pour la gate de fidélité.

## Options envisagées

| Option | Avantages | Inconvénients |
|---|---|---|
| qwen3.5:4b via Ollama (CPU) | Déjà validé au Lab 9, gratuit, local | Évaluation Ragas lente |
| Modèle plus petit (1-2B) | Plus rapide, moins de RAM | Réponses et jugements moins fiables |
| API LLM externe | Rapide, CI GitHub possible | Coût, secret, non reproductible hors ligne |

## Décision

Nous utilisons qwen3.5:4b servi par Ollama, comme au Lab 9 (fidélité 0,90 sur 5 questions,
rag/reports/ragas_summary.json). La RAM consommée sera mesurée et ajoutée ici avant acceptation.

## Conséquences

- **Positives :** aucun coût, réutilisation du Lab 9, exécution hors ligne.
- **Négatives / dette acceptée :** évaluation lente, donc gate limitée à 10 questions.
- **Vérification :** la gate Ragas échoue sur une régression volontaire (mauvais découpage).
