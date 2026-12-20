"""Chargement du modèle et prévision horaire de J+1."""

from __future__ import annotations

from functools import lru_cache

import joblib
import pandas as pd

from .config import MODELE_PATH
from .data import charger_jeu_prepare


@lru_cache(maxsize=1)
def _charger():
    # joblib exécute du code à la lecture : ne charger que nos propres modèles
    return joblib.load(MODELE_PATH), charger_jeu_prepare()


def predire_lendemain(batiment: str, jour: str) -> pd.DataFrame:
    """Prévision des 24 h du 'jour' (AAAA-MM-JJ), produite la veille à 11 h."""
    artefact, df = _charger()
    cible = df[
        (df["building_id"] == batiment)
        & (df["timestamp"].dt.normalize() == pd.Timestamp(jour))
    ]
    if len(cible) != 24:
        raise ValueError(f"Jour {jour} absent des données (2016-2017).")
    pred = artefact["modele"].predict(cible[artefact["colonnes"]])
    return pd.DataFrame({
        "timestamp": cible["timestamp"].to_numpy(),
        "prevu_kwh": pred,
        "reel_kwh": cible["kwh"].to_numpy(),
    })