"""Tests unitaires des fonctions de nettoyage et de sélection (données synthétiques, sans data/)."""
import numpy as np
import pandas as pd
import pytest
 
from prevision_consommation_electrique import data
 
 
def serie_horaire(valeurs, debut="2016-03-07"):  # un lundi
    idx = pd.date_range(debut, periods=len(valeurs), freq="h", name="timestamp")
    return pd.DataFrame({"b1": np.asarray(valeurs, dtype=float)}, index=idx)
 
 
def test_runs_longueur_des_series():
    masque = pd.Series([False, True, True, True, False, True])
    assert data.runs(masque).tolist() == [0, 3, 3, 3, 0, 1]
 
 
def test_plus_long_trou():
    s = pd.Series([1, np.nan, np.nan, 3, np.nan, 5, np.nan, np.nan, np.nan])
    assert data.plus_long_trou(s) == 3
 
 
def test_valeur_negative_detectee():
    X = serie_horaire([10.0] * 48)
    X.iloc[5, 0] = -3
    masques = data.detecter_suspects(X, zero_h=24, fige_h=6, k=6)
    assert masques["negatifs"].iloc[5, 0] and masques["negatifs"].sum().sum() == 1
 
 
def test_zeros_longs_detectes_mais_pas_les_courts():
    X = serie_horaire(np.arange(1, 101) % 7 + 10)
    X.iloc[10:40, 0] = 0   # 30 h de zéros
    X.iloc[60:65, 0] = 0   # 5 h de zéros
    zeros = data.detecter_suspects(X, zero_h=24, fige_h=6, k=6)["zeros_longs"]["b1"]
    assert zeros.iloc[10:40].all() and not zeros.iloc[60:65].any()
 
 
def test_valeur_figee_detectee():
    X = serie_horaire(np.arange(1, 101) % 7 + 10)
    X.iloc[20:28, 0] = 42.0   # 8 h identiques
    assert data.detecter_suspects(X, zero_h=24, fige_h=6, k=6)["figes"]["b1"].iloc[20:28].any()
 
 
def test_pic_aberrant_detecte():
    jours = np.tile(np.r_[np.full(8, 20.0), np.full(10, 80.0), np.full(6, 25.0)], 28)  # cycle journalier, 4 semaines
    X = serie_horaire(jours + np.random.default_rng(0).normal(0, 1, len(jours)))
    X.iloc[300, 0] *= 15
    assert data.detecter_suspects(X, zero_h=24, fige_h=6, k=6)["aberrants"].iloc[300, 0]
 
 
def test_petits_trous_interpoles_et_marques():
    X = serie_horaire(np.arange(1, 49) + 10)
    X.iloc[10:12, 0] = np.nan   # trou de 2 h
    X.iloc[20:26, 0] = np.nan   # trou de 6 h
    rempli, interpole = data.interpoler_petits_trous(X, max_h=3)
    assert rempli.iloc[10:12, 0].notna().all() and interpole.iloc[10:12, 0].all()
    assert rempli.iloc[20:26, 0].isna().all() and not interpole.iloc[20:26, 0].any()
 
 
def test_nettoyage_complet_marque_les_valeurs_interpolees():
    X = serie_horaire(np.arange(1, 200) % 11 + 10)
    X.iloc[50, 0] = -5   # négatif isolé -> NaN -> interpolé
    nettoye, interpole, _ = data.nettoyer_electricite(X)
    assert nettoye.iloc[50, 0] > 0 and interpole.iloc[50, 0]
 
 
def test_tirage_stratifie_reproductible_et_equilibre():
    usages = ["Education"] * 8 + ["Office"] * 6 + ["Lodging/residential"] * 6
    cand = pd.DataFrame({"primaryspaceusage": usages}, index=[f"b{i}" for i in range(20)])
    a = data.tirage_stratifie(cand, n=10, min_par_usage=2, graine=42)
    b = data.tirage_stratifie(cand, n=10, min_par_usage=2, graine=42)
    assert a == b and len(a) == 10 == len(set(a))
    assert (cand.loc[a].groupby("primaryspaceusage").size() >= 2).all()
 
 
def test_tirage_stratifie_refuse_trop_peu_de_candidats():
    cand = pd.DataFrame({"primaryspaceusage": ["Office"] * 3}, index=["a", "b", "c"])
    with pytest.raises(ValueError):
        data.tirage_stratifie(cand, n=5, min_par_usage=2)
 
 
def test_decouper_chrono_sans_chevauchement():
    jeu = pd.DataFrame({"timestamp": pd.date_range("2016-12-30", periods=96, freq="h")})
    train, test = data.decouper_chrono(jeu, "2017-01-01")
    assert train["timestamp"].max() < test["timestamp"].min() and len(train) + len(test) == len(jeu)
 
 
def test_meteo_trace_devient_zero_et_valeur_absurde_devient_nan():
    idx = pd.date_range("2016-01-01", periods=4, freq="h")
    w = pd.DataFrame({"airTemperature": [10.0, 11.0, 200.0, 12.0], "precipDepth1HR": [-1.0, 0.5, 597.0, 0.0]}, index=idx)
    propre = data.nettoyer_valeurs_meteo(w)
    assert propre["precipDepth1HR"].iloc[0] == 0.0                      # trace -> 0
    assert np.isnan(propre["precipDepth1HR"].iloc[2]) and np.isnan(propre["airTemperature"].iloc[2])
    assert propre["airTemperature"].iloc[0] == 10.0
