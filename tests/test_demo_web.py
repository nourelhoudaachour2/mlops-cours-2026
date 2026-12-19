"""Lab 10 : page de démonstration (/) et données du formulaire (packaging/model/form.json)."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FORM = ROOT / "packaging" / "model" / "form.json"


def test_accueil_sert_le_formulaire(api):
    r = api.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "<form" in r.text and "/predict" in r.text


def test_donnees_du_formulaire(api):
    r = api.get("/form")
    assert r.status_code == 200
    assert "project_url" in r.json()


def test_swagger_toujours_disponible(api):
    r = api.get("/docs")
    assert r.status_code == 200
    assert "/static/swagger/swagger-ui-bundle.js" in r.text  # servi par l'API, sans CDN
    assert api.get("/static/swagger/swagger-ui-bundle.js").status_code == 200
    assert api.get("/openapi.json").json()["info"]["description"]


def test_variantes_d_explication_hors_metriques(api):
    from pipelines.gitops import payload

    def suivies() -> list[str]:  # décisions et scores : ce que lisent dashboards et drift
        text = api.get("/metrics").text
        keep = ("ml_predictions_total", "ml_prediction_score_count")
        return [line for line in text.splitlines() if line.startswith(keep)]

    before = suivies()
    r = api.post("/predict", json=payload(n=2), headers={"X-Explain": "1"})
    assert r.status_code == 200
    assert len(r.json()["predictions"]) == 2
    assert suivies() == before


def test_form_versionne_conforme_au_contrat(contract):
    if not FORM.exists():
        pytest.skip("form.json pas encore généré")
    form = json.loads(FORM.read_text(encoding="utf-8"))
    assert set(form["categories"]) == set(contract.categorical)
    assert set(form["numeric"]) == set(contract.numeric)
    assert sorted(form["order"]) == sorted(contract.features)
    assert set(form["labels"]) == set(contract.features)
    assert set(form["value_labels"]) == set(contract.categorical)
    assert set(form["reference"]) == set(contract.features)
    assert len(form["examples"]) == 3
    for ex in form["examples"].values():
        assert set(ex["row"]) == set(contract.features)
        assert 0.0 <= ex["probability"] <= 1.0
