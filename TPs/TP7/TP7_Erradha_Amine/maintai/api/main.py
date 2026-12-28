"""API MaintAI. Lancement : uvicorn maintai.api.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from maintai import __version__
from maintai.api.schemas import HealthOut, PredictionOut, SensorReading
from maintai.api.security import require_api_key
from maintai.config import get_settings
from maintai.monitoring import log_requests
from maintai.predict import Predictor


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:  # modèle chargé une seule fois, au démarrage
        app.state.predictor = Predictor(get_settings())
    except FileNotFoundError:
        app.state.predictor = None
    yield


app = FastAPI(title="MaintAI API", version=__version__, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-API-Key"])
app.middleware("http")(log_requests)
router = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])


@app.get("/health", response_model=HealthOut)
def health(request: Request):
    return {"status": "ok", "model_loaded": request.app.state.predictor is not None}


@router.post("/predict", response_model=PredictionOut)
def predict(reading: SensorReading, request: Request):
    predictor = request.app.state.predictor
    if predictor is None:
        raise HTTPException(503, "Modèle non chargé : lancez python -m maintai.train")
    return predictor.predict(reading.model_dump())


app.include_router(router)
