"""API de scoring : sert le modèle ONNX exporté à l'étape 1.

Le schéma d'entrée est construit à partir de dataset.yaml : aucune colonne n'est écrite
ici, changer de dataset ne demande aucune modification de ce fichier.

Lab 7 : l'API est instrumentée. GET /metrics expose des métriques Prometheus (trafic,
latence, erreurs, scores, décisions, décisions par groupe sensible) et chaque prédiction
est journalisée en JSON sur la sortie standard (collectée par Alloy -> Loki, relue par le
job de drift).

Lancement local (depuis la racine du repo) :
    uv run python -m uvicorn app.serve:app --app-dir packaging --port 8000
"""

import bisect
import json
import logging
import os
import sys
from pathlib import Path
from typing import Annotated, Any

import numpy as np
import onnxruntime as ort
from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    GC_COLLECTOR,
    PLATFORM_COLLECTOR,
    PROCESS_COLLECTOR,
    CollectorRegistry,
    Counter,
    Histogram,
    Info,
    disable_created_metrics,
    generate_latest,
)
from pydantic import BaseModel, ConfigDict, Field, create_model

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))
from src.dataset_config import load_config  # noqa: E402

API_VERSION = os.getenv("APP_VERSION", "1.0.0")
MAX_BATCH = int(os.getenv("MAX_BATCH", "1000"))
MODEL_PATH = Path(os.getenv("MODEL_PATH", ROOT / "packaging" / "model" / "model.onnx"))

cfg = load_config(os.getenv("DATASET_CONFIG", ROOT / "dataset.yaml"))
session = ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])
meta_path = MODEL_PATH.with_name("metadata.json")
metadata: dict[str, Any] = json.loads(meta_path.read_text()) if meta_path.exists() else {}
THRESHOLD = float(os.getenv("DECISION_THRESHOLD", metadata.get("threshold", cfg.cost_threshold())))
MODEL_VERSION = str(metadata.get("model_version", "unknown"))
MODEL_NAME = str(metadata.get("model_name", "scoring-model"))
MODEL_KEYS = ("model_name", "model_alias", "model_version", "run_id", "onnx_sha256", "exported_at")

# --- Lab 10 : page de démonstration (/) et exemples Swagger, tirés de vraies demandes du jeu
# de test (packaging/make_form_data.py). Absents (tests, ancienne image) : l'API marche sans.
form_path = MODEL_PATH.with_name("form.json")
FORM: dict[str, Any] = (
    json.loads(form_path.read_text(encoding="utf-8")) if form_path.exists() else {}
)
EXAMPLES = {
    f"exemple-{i}": {"summary": label, "value": {"instances": [ex["row"]]}}
    for i, (label, ex) in enumerate(FORM.get("examples", {}).items(), start=1)
}
PROJECT_URL = os.getenv("PROJECT_URL", "")  # lien du repo, posé au déploiement
STATIC_DIR = Path(__file__).resolve().parent / "static"
SWAGGER_DIR = STATIC_DIR / "swagger"  # Swagger UI servi par l'API : pas de CDN
DESCRIPTION = (
    f"Service de scoring du projet MLOps (jeu de données **{cfg.name}**). Le modèle "
    f"**{MODEL_NAME} v{MODEL_VERSION}**, exporté en ONNX depuis le registre MLflow, estime "
    f"la probabilité qu'une demande appartienne à la classe **{cfg.positive_class}**. "
    f"Au-delà du seuil de décision **{THRESHOLD:.4f}**, fixé par le coût des erreurs, la "
    "demande est refusée.\n\n"
    "**Essayer :** ouvrez `POST /predict`, choisissez un exemple réel dans la liste, puis "
    "*Execute*. Une version plus simple est disponible sur le "
    "[formulaire de démonstration](/)."
    + (f"\n\nCode, rapport et documentation : [dépôt GitHub]({PROJECT_URL})" if PROJECT_URL else "")
)
TAGS = [
    {"name": "Prédiction", "description": "Évaluer des demandes avec le modèle en production."},
    {"name": "Modèle", "description": "Version, seuil de décision et variables du modèle."},
    {"name": "Supervision", "description": "État du service."},
]

# --- Métriques Prometheus (Lab 7) ---
disable_created_metrics()
REGISTRY = CollectorRegistry()
for collector in (PROCESS_COLLECTOR, PLATFORM_COLLECTOR, GC_COLLECTOR):
    REGISTRY.register(collector)

PREDICTIONS = Counter(
    "ml_predictions_total",
    "Décisions rendues (outcome=1 : classe positive de dataset.yaml, ici un refus)",
    ["model", "version", "outcome"],
    registry=REGISTRY,
)
LATENCY = Histogram(
    "ml_inference_latency_seconds",
    "Durée de traitement d'une requête /predict (validation exclue)",
    buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5],
    registry=REGISTRY,
)
SCORES = Histogram(
    "ml_prediction_score",
    "Score servi : probabilité de la classe positive",
    buckets=[round(0.05 * i, 2) for i in range(1, 20)],
    registry=REGISTRY,
)
GROUP_PREDICTIONS = Counter(
    "ml_predictions_by_group_total",
    "Décisions par groupe d'un attribut sensible de dataset.yaml (équité, Lab 8)",
    ["attribute", "group", "outcome"],
    registry=REGISTRY,
)
HTTP_REQUESTS = Counter(
    "http_requests_total",
    "Requêtes HTTP par route (modèle de chemin) et code de réponse",
    ["method", "handler", "code"],
    registry=REGISTRY,
)
MODEL_INFO = Info("ml_model", "Modèle servi par cette instance de l'API", registry=REGISTRY)
MODEL_INFO.info(
    {
        "model": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "api_version": API_VERSION,
        "threshold": f"{THRESHOLD:.4f}",
    }
)

SENSITIVE = [s for s in cfg.sensitive if s.column in cfg.features]
MAX_GROUPS = int(os.getenv("MAX_GROUPS_PER_ATTRIBUTE", "20"))
_known_groups: dict[str, set[str]] = {s.column: set() for s in SENSITIVE}


def group_of(s, value: Any) -> str:
    if value is None:
        return "missing"
    if s.bins is None:
        group = str(value)
    else:
        i = bisect.bisect_right(s.bins, value) - 1
        if not 0 <= i < len(s.bins) - 1:
            return "missing"
        group = s.labels[i] if s.labels else f"[{s.bins[i]}, {s.bins[i + 1]})"
    known = _known_groups[s.column]
    if group not in known and len(known) >= MAX_GROUPS:
        return "other"
    known.add(group)
    return group


# --- Journal des prédictions ---
LOG_PREDICTIONS = os.getenv("LOG_PREDICTIONS", "true").lower() in ("1", "true", "yes")
prediction_log = logging.getLogger("scoring.predictions")
if not prediction_log.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(message)s"))
    prediction_log.addHandler(_handler)
    prediction_log.setLevel(logging.INFO)
    prediction_log.propagate = False


# --- Schéma d'entrée généré depuis dataset.yaml ---
Numeric = Annotated[float | None, Field(strict=True, allow_inf_nan=False)]
Categorical = Annotated[str | None, Field(strict=True, min_length=1)]
Instance = create_model(
    "Instance",
    __config__=ConfigDict(extra="forbid"),
    **{c: (Numeric, ...) for c in cfg.numeric},
    **{c: (Categorical, ...) for c in cfg.categorical},
)


class PredictRequest(BaseModel):
    instances: list[Instance] = Field(..., min_length=1, max_length=MAX_BATCH)


class Prediction(BaseModel):
    probability: float
    prediction: int


class PredictResponse(BaseModel):
    model_version: str
    positive_class: str
    threshold: float
    predictions: list[Prediction]


app = FastAPI(
    title=f"Scoring API — {cfg.name}",
    version=API_VERSION,
    description=DESCRIPTION,
    openapi_tags=TAGS,
    docs_url=None,
)
if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def count_requests(request: Request, call_next):
    code = 500
    try:
        response = await call_next(request)
        code = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        handler = getattr(route, "path", "other")
        HTTP_REQUESTS.labels(request.method, handler, str(code)).inc()


def score(rows: list[dict[str, Any]]) -> np.ndarray:
    feed = {c: np.array([[r[c]] for r in rows], dtype=np.float64) for c in cfg.numeric}
    feed |= {c: np.array([[r[c] or ""] for r in rows], dtype=object) for c in cfg.categorical}
    (proba,) = session.run(["probabilities"], feed)
    return proba[:, 1]


def observe(rows: list[dict[str, Any]], proba: np.ndarray, decisions: list[int]) -> None:
    for outcome in (0, 1):
        n = decisions.count(outcome)
        if n:
            PREDICTIONS.labels(MODEL_NAME, MODEL_VERSION, str(outcome)).inc(n)
    for p in proba:
        SCORES.observe(float(p))
    for s in SENSITIVE:
        for row, outcome in zip(rows, decisions, strict=True):
            GROUP_PREDICTIONS.labels(s.column, group_of(s, row[s.column]), str(outcome)).inc()
    if LOG_PREDICTIONS:
        for row, p, outcome in zip(rows, proba, decisions, strict=True):
            prediction_log.info(
                json.dumps(
                    {
                        "event": "prediction",
                        "model_version": MODEL_VERSION,
                        "api_version": API_VERSION,
                        "probability": round(float(p), 6),
                        "prediction": outcome,
                        "features": row,
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
            )


@app.get("/", include_in_schema=False)
def home():
    page = STATIC_DIR / "index.html"
    if page.exists():
        return HTMLResponse(page.read_text(encoding="utf-8"))
    return RedirectResponse("/docs")


@app.get("/docs", include_in_schema=False)
def docs():
    assets = {}
    if (SWAGGER_DIR / "swagger-ui-bundle.js").exists():
        assets = {
            "swagger_js_url": "/static/swagger/swagger-ui-bundle.js",
            "swagger_css_url": "/static/swagger/swagger-ui.css",
            "swagger_favicon_url": "/static/swagger/favicon-32x32.png",
        }
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=f"{app.title} — documentation",
        swagger_ui_parameters={
            "docExpansion": "list",
            "defaultModelsExpandDepth": -1,
            "tryItOutEnabled": True,
            "displayRequestDuration": True,
        },
        **assets,
    )


@app.get("/form", include_in_schema=False)
def form():
    return FORM | {"project_url": PROJECT_URL}


@app.get("/health", tags=["Supervision"], summary="Vérifier que le service répond")
def health():
    return {"status": "ok", "model_loaded": True}


@app.get("/metadata", tags=["Modèle"], summary="Modèle servi, seuil de décision et variables")
def get_metadata():
    return {
        "api_version": API_VERSION,
        "dataset": cfg.name,
        "target": cfg.target,
        "positive_class": str(cfg.positive_class),
        "threshold": THRESHOLD,
        "features": {"numeric": cfg.numeric, "categorical": cfg.categorical},
        "model": {k: metadata.get(k) for k in MODEL_KEYS},
    }


@app.get("/version", tags=["Modèle"], summary="Version de l'API et du modèle")
def version():
    return {"version": API_VERSION, "model_version": MODEL_VERSION}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


@app.post(
    "/predict",
    response_model=PredictResponse,
    tags=["Prédiction"],
    summary="Évaluer une ou plusieurs demandes",
    description=(
        "Chaque demande de `instances` reçoit la probabilité de la classe à risque et la "
        "décision au seuil du modèle (1 = classe à risque, donc refus)."
    ),
)
def predict(
    req: Annotated[PredictRequest, Body(openapi_examples=EXAMPLES or None)],
    request: Request,
):
    with LATENCY.time():
        rows = [i.model_dump() for i in req.instances]
        try:
            proba = score(rows)
        except Exception as e:
            raise HTTPException(500, str(e)) from e
        decisions = [int(p >= THRESHOLD) for p in proba]
        # Lab 10 : les variantes calculées par la page de démonstration pour expliquer une
        # décision (en-tête X-Explain) ne comptent ni dans les métriques ni dans le journal.
        if request.headers.get("x-explain") != "1":
            observe(rows, proba, decisions)
        return PredictResponse(
            model_version=MODEL_VERSION,
            positive_class=str(cfg.positive_class),
            threshold=THRESHOLD,
            predictions=[
                Prediction(probability=float(p), prediction=d)
                for p, d in zip(proba, decisions, strict=True)
            ],
        )
