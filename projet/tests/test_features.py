import numpy as np
import pandas as pd
 
from monprojet.config import DATE_TEST, HEURE_PRODUCTION
from monprojet.data import ajouter_retards, decouper
 
 
def faux_jeu(n: int = 24 * 30) -> pd.DataFrame:
    ts = pd.date_range("2016-09-01", periods=n, freq="h")
    return pd.DataFrame({"timestamp": ts, "building_id": "b1",
                         "kwh": np.arange(n, dtype=float), "kwh_imputed": False})
 
 
def test_retard_168_est_la_valeur_du_passe():
    out = ajouter_retards(faux_jeu())
    ligne = out.iloc[300]
    assert ligne["lag_168"] == ligne["kwh"] - 168
 
 
def test_lag_24_absent_apres_heure_de_production():
    out = ajouter_retards(faux_jeu())
    heure = out["timestamp"].dt.hour
    assert out.loc[heure >= HEURE_PRODUCTION, "lag_24"].isna().all()
    assert out.loc[(heure < HEURE_PRODUCTION) & (out.index >= 24), "lag_24"].notna().all()
 
 
def test_retards_longs_disponibles_toutes_heures():
    out = ajouter_retards(faux_jeu())
    assert out.loc[out.index >= 336, ["lag_48", "lag_168", "lag_336"]].notna().all().all()
 
 
def test_decoupage_chronologique_sans_chevauchement():
    ts = pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h")
    df = pd.DataFrame({"timestamp": ts})
    train, val, test = decouper(df)
    assert train["timestamp"].max() < val["timestamp"].min()
    assert val["timestamp"].max() < test["timestamp"].min()
    assert test["timestamp"].min() == pd.Timestamp(DATE_TEST)
    assert len(train) + len(val) + len(test) == len(df)
