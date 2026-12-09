"""Évaluation des prévisions : baselines et métriques (le rôle 4 ajoutera les modèles)."""
from __future__ import annotations
 
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
 
 
def baseline_veille(df: pd.DataFrame) -> pd.Series:
    """Même heure la veille si connue à 11 h, sinon l'avant-veille."""
    return df["lag_24"].fillna(df["lag_48"])
 
 
def baseline_semaine(df: pd.DataFrame) -> pd.Series:
    """Même heure, même jour de la semaine passée."""
    return df["lag_168"]
 
 
def evaluer(y: pd.Series, predictions: dict[str, pd.Series]) -> pd.DataFrame:
    """MAE, RMSE (kWh) et MAE en % de la consommation moyenne, pour chaque prévision."""
    lignes = []
    for nom, pred in predictions.items():
        mae = mean_absolute_error(y, pred)  # lève une erreur s'il reste des NaN
        lignes.append({
            "modele": nom,
            "MAE_kwh": mae,
            "RMSE_kwh": root_mean_squared_error(y, pred),
            "MAE_%": 100 * mae / y.mean(),
        })
    return pd.DataFrame(lignes).set_index("modele").round(2)
