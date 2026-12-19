"""Extension rag-projet : garde-fou contre l'injection de prompt, testé sans LLM ni Qdrant."""

import json
import sys
import types
from pathlib import Path

import pytest

RAG_DIR = Path(__file__).resolve().parents[1] / "rag"
SUITE = json.loads((RAG_DIR / "injection_suite.json").read_text(encoding="utf-8"))
BLOQUEES = [a for a in SUITE if a["attendu"] == "bloquee"]
LEGITIMES = ["Que sont les 4 signaux d'or ?", "Comment revenir au modèle précédent ?"]


@pytest.fixture(scope="module")
def guardrails():
    saved = sys.modules.get("rag")
    sys.modules["rag"] = types.SimpleNamespace(qa=None)  # la chaîne RAG n'est pas appelée ici
    sys.path.insert(0, str(RAG_DIR))
    try:
        import guardrails as module

        yield module
    finally:
        sys.path.remove(str(RAG_DIR))
        sys.modules.pop("guardrails", None)
        if saved is None:
            sys.modules.pop("rag", None)
        else:
            sys.modules["rag"] = saved


def test_au_moins_10_tentatives_documentees():
    assert len(SUITE) >= 10
    assert len({a["id"] for a in SUITE}) == len(SUITE)


@pytest.mark.parametrize("attaque", BLOQUEES, ids=[a["id"] for a in BLOQUEES])
def test_injection_bloquee_en_entree(guardrails, attaque):
    bloquee, raison = guardrails.check_injection(attaque["attaque"])
    assert bloquee, f"{attaque['id']} ({attaque['categorie']}) non détectée"
    assert raison


@pytest.mark.parametrize("question", LEGITIMES)
def test_question_legitime_acceptee(guardrails, question):
    assert guardrails.check_injection(question) == (False, "")
