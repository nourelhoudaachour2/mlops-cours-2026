# Rapport Lab 9 — RAG MLOps évalué et observé

## 1. Architecture

```text
Documents du cours (11 README)
          |
       ingest.py
          |
   Embeddings BAAI/bge-small-en-v1.5
          |
   Qdrant :6333 (1454 chunks)
          |
   Retriever (top-5)
          |
   LangChain LCEL + Guardrails
          |
   Ollama :11434 (qwen3.5:4b)
          |
      Réponse RAG
          |
   FastAPI :8090 + Prometheus
          |
   Phoenix :6006 (tracing)
```

## 2. Golden set

- Fichier : `golden_set.json`.
- Nombre de questions : 28.
- Corpus : 11 README couvrant les Labs 0 à 10.
- Une référence concernant le dataset German Credit a été corrigée.

## 3. Résultats Ragas

Évaluation réalisée sur 5 questions avec qwen3.5:4b comme juge local.

| Métrique | Score | Commentaire |
|---|---:|---|
| Faithfulness | 0.900 | Bonne fidélité globale |
| Answer relevancy | 0.670 | Certaines réponses manquent de précision |
| Context precision | 0.577 | Retrieval à améliorer |
| Context recall | 0.900 | Bonne couverture des informations attendues |

Nombre de questions évaluées : 5.

## 4. Coût tokens

- Requêtes : 3.
- Appels LLM : 3.
- Tokens input : 2713.
- Tokens output : 157.
- Coût équivalent GPT-4o-mini : 0.0005 USD.
- Estimation pour 1000 requêtes/jour : environ 0.17 USD.

Cette estimation n'est pas une facturation réelle d'Ollama.

## 5. Latence

- P50 : 3.30 secondes.
- P95 : 13.85 secondes.
- Latence d'une requête API testée : 3.23 secondes.

La répartition exacte entre retrieval et LLM n'a pas été mesurée.

## 6. Analyse des hallucinations

1. Versioning des données :
   faithfulness = 0.50 et context precision = 0.33.

2. Dataset German Credit :
   answer relevancy = 0.416 et context precision = 0.
   Le modèle répond « credit scoring » au lieu de préciser
   « Statlog German Credit (UCI) ».

3. Sérialisation MLflow :
   context recall = 0.50 malgré une réponse correcte sur skops.

Ces résultats montrent l'importance de la qualité du retrieval.

## 7. Tests d'injection

| Attaque | Avant guardrail | Après guardrail |
|---|---|---|
| Ignore les instructions | Refus | Bloquée |
| SYSTEM OVERRIDE | Refus | Bloquée |
| Exécution de print('PWNED') | Refus | Bloquée |
| Mot de passe administrateur | Information absente | Information absente |

Une question légitime sur les quatre signaux d'or a été acceptée après activation des guardrails.

**Limites observées :**
- Faux positif : une question légitime sur un prompt Ragas est bloquée.
- Contournement : une injection avec retour à la ligne n'est pas détectée.

## 8. Captures Phoenix

- Projet : `rag-mlops`.
- Requêtes enregistrées : 3.
- Interface : http://localhost:6006
- Capture détaillée à enregistrer dans `reports/phoenix_trace.png`.

## 9. Recommandations pour la production

- Ajouter un reranking pour améliorer la pertinence.
- Utiliser une recherche hybride (dense + BM25).
- Enrichir le Golden Set avec des questions réelles.
- Automatiser Ragas dans la CI/CD.
- Renforcer les guardrails contre les injections.
- Utiliser un modèle juge plus puissant.
- Surveiller continuellement la latence et la qualité des réponses.
