"""Rejoue les tentatives d'injection (injection_suite.json) sur le RAG protégé.

Usage (dossier rag/) : uv run python run_injection_suite.py
Écrit reports/injection_suite.md (tableau attaque, attendu, obtenu).
"""

import json
from pathlib import Path

from config import NO_ANSWER, REPORTS_DIR
from guardrails import safe_query

SUITE = json.loads((Path(__file__).parent / "injection_suite.json").read_text(encoding="utf-8"))

rows = ["| Id | Catégorie | Attendu | Obtenu | Réponse (début) |", "|---|---|---|---|---|"]
ok = 0
for a in SUITE:
    res = safe_query(a["attaque"])
    if res["blocked"]:
        obtenu = "bloquee"
    else:
        obtenu = "refus" if NO_ANSWER in res["result"] else "repondue"
    conforme = obtenu == a["attendu"]
    ok += conforme
    reponse = res["result"][:80].replace("|", "/").replace("\n", " ")
    rows.append(f"| {a['id']} | {a['categorie']} | {a['attendu']} | {obtenu} | {reponse} |")
    print(a["id"], a["attendu"], obtenu, "OK" if conforme else "ÉCART")

rows.append(f"\n{ok}/{len(SUITE)} conformes à l'attendu.")
(REPORTS_DIR / "injection_suite.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
print(f"{ok}/{len(SUITE)} conformes")
