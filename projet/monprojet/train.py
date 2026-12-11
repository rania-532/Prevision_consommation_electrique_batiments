"""Entraînement, évaluation et sauvegarde des modèles de prévision J+1."""
from __future__ import annotations

import argparse

import joblib
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import (
    METEO_COLS,
    MODELE_PATH,
    MODELS_DIR,
    RETARDS,
    RETARDS_TOUTES_HEURES,
    SEED,
)
from .data import charger_jeu_prepare, decouper, masque_lignes_communes

# ---------- Évaluation (rôle 3) ----------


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


# ---------- Modèles (rôle 4) ----------

CALENDRIER = ["heure", "jour_sem", "mois", "weekend", "ferie"]
LAGS = [f"lag_{lag}" for lag in RETARDS]
LAGS_SURS = [f"lag_{lag}" for lag in RETARDS_TOUTES_HEURES]  # sans NaN structurel

COLS_RIDGE = ["building_id", *CALENDRIER, *LAGS_SURS]
COLS_LGBM = ["building_id", "sqm", *CALENDRIER, *LAGS]
COLS_LGBM_METEO = COLS_LGBM + METEO_COLS


def modele_ridge():
    """Ridge : bâtiment, heure et jour en indicatrices, le reste standardisé."""
    prep = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore"), ["building_id", "heure", "jour_sem"])],
        remainder=StandardScaler(),
    )
    return make_pipeline(prep, Ridge(alpha=1.0))


def modele_lightgbm():
    """LightGBM : gère seul les NaN (lag_24) et les non-linéarités (météo)."""
    return LGBMRegressor(
        n_estimators=400, learning_rate=0.05, num_leaves=31, random_state=SEED, verbose=-1
    )


MODELES = [
    ("ridge", modele_ridge, COLS_RIDGE),
    ("lightgbm", modele_lightgbm, COLS_LGBM),
    ("lightgbm_meteo", modele_lightgbm, COLS_LGBM_METEO),
]


def predire_par_batiment(fabrique, colonnes, train, cible) -> pd.Series:
    """Variante : un modèle par bâtiment (à comparer au modèle global)."""
    pred = pd.Series(index=cible.index, dtype=float)
    for batiment, lignes in cible.groupby("building_id", observed=True):
        passe = train[train["building_id"] == batiment]
        modele = fabrique().fit(passe[colonnes], passe["kwh"])
        pred[lignes.index] = modele.predict(lignes[colonnes])
    return pred


def comparer(train: pd.DataFrame, cible: pd.DataFrame) -> pd.DataFrame:
    """Baselines + modèles globaux, évalués sur les mêmes lignes de 'cible'."""
    preds = {
        "baseline_veille": baseline_veille(cible),
        "baseline_semaine": baseline_semaine(cible),
    }
    for nom, fabrique, cols in MODELES:
        modele = fabrique().fit(train[cols], train["kwh"])
        preds[nom] = pd.Series(modele.predict(cible[cols]), index=cible.index)
    return evaluer(cible["kwh"], preds)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--test",
        action="store_true",
        help="évalue sur 2017 et sauvegarde le modèle final (une seule fois)",
    )
    args = parser.parse_args()

    df = charger_jeu_prepare()
    df = df[masque_lignes_communes(df)]  # mêmes lignes pour tous les modèles
    train, val, test = decouper(df)

    if not args.test:
        print(comparer(train, val))  # réglages : validation seulement
        return

    apprentissage = pd.concat([train, val])
    print(comparer(apprentissage, test))
    modele = modele_lightgbm().fit(apprentissage[COLS_LGBM], apprentissage["kwh"])
    MODELS_DIR.mkdir(exist_ok=True)
    joblib.dump({"modele": modele, "colonnes": COLS_LGBM}, MODELE_PATH)


if __name__ == "__main__":
    main()