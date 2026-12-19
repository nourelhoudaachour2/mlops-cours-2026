"""Gate Ragas de l'extension rag-projet : échoue si la qualité du RAG passe sous les seuils.

Usage (dossier rag/) : uv run python gate.py [--collection NOM]
Paramètres et seuils : gate_config.yaml (versionné). Code retour 1 si la gate échoue.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

RAG_DIR = Path(__file__).resolve().parent
cfg = yaml.safe_load((RAG_DIR / "gate_config.yaml").read_text(encoding="utf-8"))

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--collection", default=cfg["collection"], help="collection Qdrant évaluée")
parser.add_argument("--questions", type=int, default=cfg["questions"], help="nombre de questions")
args = parser.parse_args()

env = os.environ | {
    "QDRANT_COLLECTION": args.collection,
    "GOLDEN_SET": cfg["golden_set"],
    "RAGAS_LIMIT": str(args.questions),
    "RAGAS_METRICS": ",".join(cfg["seuils"]),
    "RAGAS_REPORT_NAME": "gate",
}
subprocess.run([sys.executable, "evaluate_rag.py"], cwd=RAG_DIR, env=env, check=True)

summary = json.loads((RAG_DIR / "reports" / "gate_summary.json").read_text(encoding="utf-8"))
echecs = [
    f"{m} = {summary[m]} < {seuil}"
    for m, seuil in cfg["seuils"].items()
    if not summary[m] >= seuil  # NaN (juge en échec) fait aussi échouer la gate
]
print(f"Gate Ragas (collection {args.collection}) : {summary}")
if echecs:
    print("GATE ÉCHOUÉE : " + " ; ".join(echecs))
    sys.exit(1)
print("GATE OK")
