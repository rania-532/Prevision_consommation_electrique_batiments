import numpy as np
import pandas as pd

from monprojet.train import COLS_LGBM, COLS_RIDGE, modele_lightgbm, modele_ridge


def faux_tableau(n: int = 200) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    df = pd.DataFrame({
        "building_id": pd.Categorical(["a", "b"] * (n // 2)),
        "sqm": 1000.0,
        "heure": rng.integers(0, 24, n),
        "jour_sem": rng.integers(0, 7, n),
        "mois": 1,
        "weekend": 0,
        "ferie": 0,
        "kwh": rng.random(n),
    })
    for lag in (24, 48, 168, 336):
        df[f"lag_{lag}"] = rng.random(n)
    return df


def test_ridge_s_entraine_et_predit():
    df = faux_tableau()
    pred = modele_ridge().fit(df[COLS_RIDGE], df["kwh"]).predict(df[COLS_RIDGE])
    assert len(pred) == len(df) and not np.isnan(pred).any()


def test_lightgbm_accepte_les_nan_du_lag_24():
    df = faux_tableau()
    df.loc[df.index[::2], "lag_24"] = np.nan
    pred = modele_lightgbm().fit(df[COLS_LGBM], df["kwh"]).predict(df[COLS_LGBM])
    assert len(pred) == len(df)