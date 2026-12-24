"""API FastAPI : bâtiments, prévision J+1 et assistant documentaire."""

from datetime import date, datetime

import pandas as pd
import requests
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from monprojet.api.security import exiger, role_courant
from monprojet.config import BATIMENTS, QUESTION_MAX
from monprojet.predict import predire_lendemain
from monprojet.rag.answer import repondre
from monprojet.rag.index import construire_index

app = FastAPI(title="Prévision de consommation électrique")


class Point(BaseModel):
    timestamp: datetime
    prevu_kwh: float
    reel_kwh: float | None = None


class Prevision(BaseModel):
    batiment: str
    jour: date
    points: list[Point]


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=QUESTION_MAX)
    batiment: str | None = None
    jour: date | None = None


class Source(BaseModel):
    fichier: str
    source: str
    score: float


class Reponse(BaseModel):
    reponse: str
    sources: list[Source]
    refus: bool


def verifier_prevision(batiment: str, jour: date) -> pd.DataFrame:
    if batiment not in BATIMENTS:
        raise HTTPException(status_code=404, detail="Bâtiment inconnu")
    try:
        return predire_lendemain(batiment, jour.isoformat())
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Modèle ou données absents : lancer dvc pull")
    except ValueError as erreur:
        raise HTTPException(status_code=422, detail=str(erreur))


def resumer(df: pd.DataFrame, batiment: str) -> str:
    """Phrase courte donnée à l'assistant à la place des 24 valeurs."""
    pic = df.loc[df["prevu_kwh"].idxmax()]
    creux = df.loc[df["prevu_kwh"].idxmin()]
    return (
        f"{batiment}, {pic.timestamp:%d/%m/%Y} : "
        f"pic prévu à {pic.timestamp.hour} h ({pic.prevu_kwh:.0f} kWh), "
        f"minimum à {creux.timestamp.hour} h ({creux.prevu_kwh:.0f} kWh), "
        f"total {df['prevu_kwh'].sum():.0f} kWh."
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/batiments", dependencies=[Depends(role_courant)])
def batiments() -> list[str]:
    return BATIMENTS


@app.get(
    "/prevision/{batiment}",
    response_model=Prevision,
    dependencies=[Depends(role_courant)],
)
def prevision(batiment: str, jour: date) -> Prevision:
    df = verifier_prevision(batiment, jour)
    points = [
        Point(
            timestamp=r.timestamp,
            prevu_kwh=r.prevu_kwh,
            reel_kwh=None if pd.isna(r.reel_kwh) else r.reel_kwh,
        )
        for r in df.itertuples()
    ]
    return Prevision(batiment=batiment, jour=jour, points=points)


@app.post("/assistant", response_model=Reponse)
def assistant(demande: Question, role: str = Depends(role_courant)) -> dict:
    if (demande.batiment is None) != (demande.jour is None):
        raise HTTPException(status_code=422, detail="Donner le bâtiment et le jour ensemble")
    contexte = None
    if demande.batiment is not None and demande.jour is not None:
        contexte = resumer(verifier_prevision(demande.batiment, demande.jour), demande.batiment)
    try:
        return repondre(demande.question, role, contexte=contexte)
    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Service de langage indisponible")
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Index absent : un admin doit réindexer")
    except ValueError as erreur:
        raise HTTPException(status_code=422, detail=str(erreur))


@app.post("/assistant/reindexer", dependencies=[Depends(exiger("admin"))])
def reindexer() -> dict[str, int]:
    try:
        return {"morceaux": construire_index()}
    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Service de langage indisponible")
