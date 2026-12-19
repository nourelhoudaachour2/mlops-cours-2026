"""Prépare packaging/model/form.json : formulaire web (/) et exemples Swagger de l'API.

Les modalités et les bornes viennent du jeu d'entraînement ; les exemples sont de vraies
demandes du jeu de test, choisies avec le modèle ONNX servi : risque le plus faible, risque
le plus élevé, demande la plus proche du seuil. Aucune colonne n'est écrite ici : tout vient
de dataset.yaml. Libellés des variables : packaging/form_labels.yaml ; textes des modalités :
packaging/form_values.yaml ; ordre d'affichage : importance SHAP du Lab 8
(reports/shap_importance.json), les variables les plus influentes en premier.

Usage (racine du repo, après dvc repro et l'export ONNX) :
    uv run python packaging/make_form_data.py
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from src.dataset_config import load_config  # noqa: E402


def ordered_values(values: list[str], preferred: dict) -> list[str]:
    """Modalités dans l'ordre du fichier de traduction, puis les autres par ordre alphabétique."""
    known = [v for v in preferred if v in values]
    return known + sorted(v for v in values if v not in preferred)


def build_form(
    cfg,
    train: pd.DataFrame,
    test: pd.DataFrame,
    model_dir: Path,
    labels: dict | None = None,
    value_labels: dict | None = None,
    importance: dict | None = None,
) -> dict:
    labels, value_labels, importance = labels or {}, value_labels or {}, importance or {}
    meta = json.loads((model_dir / "metadata.json").read_text(encoding="utf-8"))
    threshold = float(meta.get("threshold", cfg.cost_threshold()))
    model = str(model_dir / "model.onnx")
    session = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    X = test[cfg.features].reset_index(drop=True)
    feed = {c: X[[c]].to_numpy(dtype=np.float64) for c in cfg.numeric}
    feed |= {c: X[[c]].astype(str).to_numpy(dtype=object) for c in cfg.categorical}
    (proba,) = session.run(["probabilities"], feed)
    p = proba[:, 1]
    picks = {
        "Profil peu risqué": int(np.argmin(p)),
        "Profil risqué": int(np.argmax(p)),
        "Cas proche du seuil": int(np.argmin(np.abs(p - threshold))),
    }

    def row(i: int) -> dict:
        r = X.iloc[i]
        return {c: float(r[c]) if c in cfg.numeric else str(r[c]) for c in cfg.features}

    numeric = {}
    for c in cfg.numeric:
        col = train[c].dropna()
        integer = bool((col == col.round()).all())
        median = float(col.median())
        numeric[c] = {
            "min": float(col.min()),
            "max": float(col.max()),
            "median": float(round(median)) if integer else median,
            "integer": integer,
        }
    categories = {}
    for c in cfg.categorical:
        values = train[c].dropna().astype(str).unique().tolist()
        categories[c] = ordered_values(values, value_labels.get(c, {}))
    return {
        "labels": {c: labels.get(c, c) for c in cfg.features},
        "value_labels": {
            c: {v: str(value_labels.get(c, {}).get(v, v)) for v in categories[c]}
            for c in cfg.categorical
        },
        "order": sorted(cfg.features, key=lambda c: -importance.get(c, 0.0)),
        "costs": {
            "false_negative": cfg.cost_false_negative,
            "false_positive": cfg.cost_false_positive,
        },
        "categories": categories,
        "numeric": numeric,
        # Demande de référence (médiane / modalité la plus fréquente) : la page de démonstration
        # mesure le poids de chaque variable en la remplaçant par cette valeur.
        "reference": {c: numeric[c]["median"] for c in cfg.numeric}
        | {c: str(train[c].mode().iloc[0]) for c in cfg.categorical},
        "examples": {
            label: {"row": row(i), "probability": round(float(p[i]), 4)}
            for label, i in picks.items()
        },
    }


def read_yaml(path: str) -> dict:
    p = Path(path)
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--train", default=str(ROOT / "data/processed/train.csv"))
    parser.add_argument("--test", default=str(ROOT / "data/processed/test.csv"))
    parser.add_argument("--model-dir", default=str(ROOT / "packaging/model"))
    parser.add_argument("--labels", default=str(ROOT / "packaging/form_labels.yaml"))
    parser.add_argument("--values", default=str(ROOT / "packaging/form_values.yaml"))
    parser.add_argument("--importance", default=str(ROOT / "reports/shap_importance.json"))
    args = parser.parse_args()
    cfg = load_config(ROOT / "dataset.yaml")
    imp_path = Path(args.importance)
    importance = (
        json.loads(imp_path.read_text(encoding="utf-8")).get("importance", {})
        if imp_path.exists()
        else {}
    )
    model_dir = Path(args.model_dir)
    train, test = pd.read_csv(args.train), pd.read_csv(args.test)
    form = build_form(
        cfg, train, test, model_dir, read_yaml(args.labels), read_yaml(args.values), importance
    )
    out = model_dir / "form.json"
    out.write_text(json.dumps(form, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for label, ex in form["examples"].items():
        print(f"{label} : probabilité {ex['probability']}")
    print(f"Écrit : {out}")


if __name__ == "__main__":
    main()
