# Gate Ragas — régression volontaire (mauvais découpage)

Même corpus (`ingest.py --project`), mêmes 3 premières questions de `golden_set_projet.json`,
mêmes seuils (`gate_config.yaml`). Seul le découpage change.

| Collection | Découpage | faithfulness | answer_relevancy | context_recall | Gate |
|---|---|---|---|---|---|
| rag_projet_controle | 1000 / 150 | 0.667 | 0.472 | 0.667 | OK |
| rag_projet_regression | 50 / 0 | 0.222 | 0.0 | 0.0 | ÉCHOUÉE |

Un premier essai à 200 / 0 n'a pas fait échouer la gate (faithfulness 0.667, answer_relevancy
0.476) : faithfulness et answer_relevancy jugent la réponse, pas la recherche. D'où l'ajout de
context_recall à la gate, qui détecte un retriever dégradé.

Commandes :
CHUNK_SIZE=50 CHUNK_OVERLAP=0 QDRANT_COLLECTION=rag_projet_regression uv run python ingest.py --project
uv run python gate.py --collection rag_projet_controle --questions 3
uv run python gate.py --collection rag_projet_regression --questions 3
