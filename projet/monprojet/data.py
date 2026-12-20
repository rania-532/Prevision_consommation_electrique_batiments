from __future__ import annotations
<<<<<<< HEAD

import numpy as np
import pandas as pd

from .config import (
    BATIMENTS,
    FIGE_H,
    FIGE_RESOLUTION_MIN,
=======
 
import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
 
from .config import (
    BATIMENTS,
    DATE_TEST,
    DATE_VALIDATION,
    FIGE_H,
    FIGE_RESOLUTION_MIN,
    HEURE_PRODUCTION,
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
    INTERIM_DIR,
    K_ABERRANTS,
    METEO_INTERP_H,
    METEO_MAX_NAN,
    METEO_SANS_INTERP,
    PLAGES_METEO,
    PROCESSED_DIR,
    RAW_DIR,
<<<<<<< HEAD
=======
    RETARDS,
    RETARDS_TOUTES_HEURES,
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
    RETIRER_ABERRANTS,
    SITE,
    TROU_INTERP_H,
    ZERO_H,
)
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def runs(masque: pd.Series) -> pd.Series:
    """Pour chaque heure où masque est True : longueur de la série consécutive de True."""
    groupe = (masque != masque.shift()).cumsum()
    return masque.groupby(groupe).transform("sum") * masque
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def plus_long_trou(serie: pd.Series) -> int:
    """Plus longue suite d'heures manquantes consécutives."""
    val = runs(serie.isna()).max()
    return int(val) if pd.notna(val) else 0
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def verifier_index_horaire(df: pd.DataFrame) -> None:
    """Vérifie que l'index temporel est trié, unique et horaire continu."""
    attendu = pd.date_range(df.index.min(), df.index.max(), freq="h")
    assert df.index.is_monotonic_increasing, "Index temporel non trié."
    assert df.index.is_unique, "Doublons dans l'index temporel."
    assert len(attendu.difference(df.index)) == 0, "Heures manquantes dans l'index."
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def masques_simples(X: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Détecte négatifs, zéros consécutifs et plateaux figés (hors faible résolution)."""
    negatif = X < 0
    zeros_long = (X == 0).apply(runs) >= ZERO_H
    fige = ((X.diff() == 0) & (X != 0)).apply(runs) >= FIGE_H
    faible_res = X.nunique() < FIGE_RESOLUTION_MIN
    if faible_res.any():
        fige.loc[:, faible_res] = False
    return negatif, zeros_long, fige
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def ecart_robuste(X: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Écart à la médiane glissante centrée par (jour_semaine, heure) et échelle MAD."""
    groupes = [X.index.dayofweek, X.index.hour]
    ref = X.groupby(groupes).transform(
        lambda s: s.rolling(5, center=True, min_periods=3).median()
    )
    ecart = X - ref
    echelle = 1.4826 * ecart.abs().median()
    return ecart, echelle.where(echelle > 0)
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def interpoler_petits_trous(
    df: pd.DataFrame, max_h: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Interpole uniquement les trous de longueur <= max_h ; retourne (df_interpole, masque_impute)."""
    longueur = df.isna().apply(runs)
    a_remplir = df.isna() & (longueur <= max_h)
    interpole = df.interpolate(method="time", limit_area="inside")
    masque_impute = a_remplir & interpole.notna()
    resultat = df.where(~masque_impute, interpole)
    return resultat, masque_impute
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def nettoyer_electricite(
    X: pd.DataFrame,
    retirer_aberrants: bool = RETIRER_ABERRANTS,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, pd.DataFrame]]:
    """Applique les règles de nettoyage électricité (notebook 03)."""
    verifier_index_horaire(X)
    negatif, zeros_long, fige = masques_simples(X)
    ecart, echelle = ecart_robuste(X.mask(negatif | zeros_long | fige))
    aberrant = ecart.abs() > K_ABERRANTS * echelle
<<<<<<< HEAD

    masque_retrait = negatif | zeros_long | fige
    if retirer_aberrants:
        masque_retrait = masque_retrait | aberrant

=======
 
    masque_retrait = negatif | zeros_long | fige
    if retirer_aberrants:
        masque_retrait = masque_retrait | aberrant
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
    Xc = X.mask(masque_retrait)
    Xf, imputed = interpoler_petits_trous(Xc, TROU_INTERP_H)
    masques = {
        "negatif": negatif,
        "zeros_long": zeros_long,
        "fige": fige,
        "aberrant": aberrant,
    }
    return Xf, imputed, masques
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def nettoyer_meteo(w_raw: pd.DataFrame, index_cible: pd.DatetimeIndex) -> pd.DataFrame:
    """Filtre, nettoie et interpole les variables météo sur l'index cible."""
    w = w_raw.copy()
    if "site_id" in w.columns and SITE is not None:
        w = w[w["site_id"] == SITE].drop(columns=["site_id"])
<<<<<<< HEAD

    w = w.drop_duplicates("timestamp").set_index("timestamp").sort_index()
    w = w.reindex(index_cible)
    w.index.name = "timestamp"

    for col in ("precipDepth1HR", "precipDepth6HR"):
        if col in w.columns:
            w[col] = w[col].where(w[col] != -1, 0.0)

=======
 
    w = w.drop_duplicates("timestamp").set_index("timestamp").sort_index()
    w = w.reindex(index_cible)
    w.index.name = "timestamp"
 
    for col in ("precipDepth1HR", "precipDepth6HR"):
        if col in w.columns:
            w[col] = w[col].where(w[col] != -1, 0.0)
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
    cols_plage = [c for c in PLAGES_METEO if c in w.columns]
    hors = pd.DataFrame(
        {c: (w[c] < PLAGES_METEO[c][0]) | (w[c] > PLAGES_METEO[c][1]) for c in cols_plage},
        index=w.index,
    )
    w = w.mask(hors)
<<<<<<< HEAD

    pct_meteo = w.isna().mean() * 100
    gardees = pct_meteo[pct_meteo <= METEO_MAX_NAN].index.tolist()
    a_interpoler = [c for c in gardees if c not in METEO_SANS_INTERP]

=======
 
    pct_meteo = w.isna().mean() * 100
    gardees = pct_meteo[pct_meteo <= METEO_MAX_NAN].index.tolist()
    a_interpoler = [c for c in gardees if c not in METEO_SANS_INTERP]
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
    w_f = w[gardees].copy()
    if a_interpoler:
        w_interp, _ = interpoler_petits_trous(w_f[a_interpoler], METEO_INTERP_H)
        w_f[a_interpoler] = w_interp
<<<<<<< HEAD

    return w_f


=======
 
    return w_f
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def _en_long(df: pd.DataFrame, nom_colonne: str) -> pd.DataFrame:
    return df.reset_index().melt(
        id_vars="timestamp", var_name="building_id", value_name=nom_colonne
    )
<<<<<<< HEAD


=======
 
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
def construire_jeu_propre(
    batiments: list[str] | None = None,
    sauvegarder: bool = True,
) -> pd.DataFrame:
    """Charge, nettoie et assemble le jeu de données long au format parquet."""
    choisis = batiments if batiments is not None else BATIMENTS
    lire = dict(
        usecols=["timestamp"] + choisis,
        parse_dates=["timestamp"],
        index_col="timestamp",
    )
    X = pd.read_csv(RAW_DIR / "electricity.csv", **lire)
    w_raw = pd.read_csv(RAW_DIR / "weather.csv", parse_dates=["timestamp"])
<<<<<<< HEAD

    meta_path = INTERIM_DIR / "batiments-retenus.csv"
    if meta_path.exists():
        meta = pd.read_csv(meta_path)
    else:
        meta = pd.DataFrame(
            {
                "building_id": choisis,
                "site_id": SITE,
                "primaryspaceusage": np.nan,
                "sqm": np.nan,
            }
        )

    Xf, imputed, _ = nettoyer_electricite(X)
    w_f = nettoyer_meteo(w_raw, X.index)

=======
 
    meta_path = INTERIM_DIR / "batiments-retenus.csv"
    if not meta_path.exists():
        raise FileNotFoundError(f"Fichier manquant : {meta_path}")
    meta = pd.read_csv(meta_path)
 
    Xf, imputed, _ = nettoyer_electricite(X)
    w_f = nettoyer_meteo(w_raw, X.index)
 
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
    long_df = (
        _en_long(Xf, "kwh")
        .merge(_en_long(imputed.astype(bool), "kwh_imputed"), on=["timestamp", "building_id"])
        .merge(_en_long(X, "kwh_raw"), on=["timestamp", "building_id"])
        .merge(meta, on="building_id", how="left")
        .merge(w_f.reset_index(), on="timestamp", how="left")
        .sort_values(["building_id", "timestamp"])
        .reset_index(drop=True)
    )
    long_df["kwh_imputed"] = long_df["kwh_imputed"].astype(bool)
<<<<<<< HEAD

    if sauvegarder:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        long_df.to_parquet(PROCESSED_DIR / "bdg2_elec_clean.parquet", index=False)

    return long_df


def ajouter_variables_temporelles(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les variables calendaires et la consommation surfacique (notebook 04)."""
=======
 
    if sauvegarder:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        long_df.to_parquet(PROCESSED_DIR / "bdg2_elec_clean.parquet", index=False)
 
    return long_df
 
 
def ajouter_variables_temporelles(df: pd.DataFrame) -> pd.DataFrame:
    """Variables calendaires (heure, jour, mois, week-end, férié) et consommation surfacique."""
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
    out = df.copy()
    ts = pd.to_datetime(out["timestamp"])
    out["annee"] = ts.dt.year
    out["mois"] = ts.dt.month
    out["jour_sem"] = ts.dt.dayofweek
    out["heure"] = ts.dt.hour
<<<<<<< HEAD
    if "sqm" in out.columns:
        out["kwh_m2"] = out["kwh"] / out["sqm"]
    return out


def masque_lignes_evaluables(df: pd.DataFrame) -> pd.Series:
    """Retourne True pour les lignes non manquantes et non interpolées (notebook 04)."""
    return df["kwh"].notna() & (~df["kwh_imputed"].astype(bool))


def retards_disponibles_lendemain(
    retards: list[int],
    heure_production: int = 11,
=======
    out["weekend"] = (out["jour_sem"] >= 5).astype(int)
    feries = USFederalHolidayCalendar().holidays(ts.min(), ts.max())
    out["ferie"] = ts.dt.normalize().isin(feries).astype(int)
    if "sqm" in out.columns:
        out["kwh_m2"] = out["kwh"] / out["sqm"]
    return out
 
 
def masque_lignes_evaluables(df: pd.DataFrame) -> pd.Series:
    """Retourne True pour les lignes non manquantes et non interpolées (notebook 04)."""
    return df["kwh"].notna() & (~df["kwh_imputed"].astype(bool))
 
 
def retards_disponibles_lendemain(
    retards: list[int],
    heure_production: int = HEURE_PRODUCTION,
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
) -> pd.DataFrame:
    """Indique pour chaque retard L et chaque heure cible (0..23) du lendemain s'il est disponible."""
    heures_cibles = np.arange(24)
    return pd.DataFrame(
        {lag: lag >= 25 + heures_cibles - heure_production for lag in retards},
        index=heures_cibles,
<<<<<<< HEAD
    )
=======
    )
 
 
def ajouter_retards(df: pd.DataFrame) -> pd.DataFrame:
    """lag_L = kwh d'il y a L heures, mis à NaN s'il n'est pas connu à HEURE_PRODUCTION."""
    out = df.sort_values(["building_id", "timestamp"]).reset_index(drop=True)
    heure = out["timestamp"].dt.hour
    dispo = retards_disponibles_lendemain(RETARDS, HEURE_PRODUCTION)
    for lag in RETARDS:
        passe = out.groupby("building_id")["kwh"].shift(lag)
        out[f"lag_{lag}"] = passe.where(heure.map(dispo[lag]))
    return out
 
 
def masque_lignes_communes(df: pd.DataFrame) -> pd.Series:
    """Lignes évaluables dont les retards 'toutes heures' sont présents (même jeu pour tous les modèles)."""
    cols = [f"lag_{lag}" for lag in RETARDS_TOUTES_HEURES]
    return masque_lignes_evaluables(df) & df[cols].notna().all(axis=1)
 
 
def decouper(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Découpage chronologique : entraînement, validation (fin 2016), test (2017)."""
    ts = df["timestamp"]
    return (
        df[ts < DATE_VALIDATION],
        df[(ts >= DATE_VALIDATION) & (ts < DATE_TEST)],
        df[ts >= DATE_TEST],
    )
 
 
def charger_jeu_prepare() -> pd.DataFrame:
    """Parquet propre + calendrier + retards : tableau prêt pour le ML."""
    df = pd.read_parquet(PROCESSED_DIR / "bdg2_elec_clean.parquet")
    df = ajouter_retards(ajouter_variables_temporelles(df))
    df["building_id"] = df["building_id"].astype("category")
    return df
 
 
if __name__ == "__main__":
    construire_jeu_propre()
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164
