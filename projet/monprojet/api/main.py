"""API FastAPI : bâtiments disponibles et prévision J+1."""

from datetime import date, datetime

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from monprojet.config import BATIMENTS
from monprojet.predict import predire_lendemain

app = FastAPI(title="Prévision de consommation électrique")


class Point(BaseModel):
    timestamp: datetime
    prevu_kwh: float
    reel_kwh: float | None = None


class Prevision(BaseModel):
    batiment: str
    jour: date
    points: list[Point]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/batiments")
def batiments() -> list[str]:
    return BATIMENTS


@app.get("/prevision/{batiment}", response_model=Prevision)
def prevision(batiment: str, jour: date) -> Prevision:
    if batiment not in BATIMENTS:
        raise HTTPException(status_code=404, detail="Bâtiment inconnu")
    try:
        df = predire_lendemain(batiment, jour.isoformat())
    except ValueError as erreur:
        raise HTTPException(status_code=422, detail=str(erreur))
    points = [
        Point(
            timestamp=r.timestamp,
            prevu_kwh=r.prevu_kwh,
            reel_kwh=None if pd.isna(r.reel_kwh) else r.reel_kwh,
        )
        for r in df.itertuples()
    ]
    return Prevision(batiment=batiment, jour=jour, points=points)