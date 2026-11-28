from __future__ import annotations

import numpy as np
import pandas as pd

from .config import (
    BATIMENTS,
    FIGE_H,
    FIGE_RESOLUTION_MIN,
    INTERIM_DIR,
    K_ABERRANTS,
    METEO_INTERP_H,
    METEO_MAX_NAN,
    METEO_SANS_INTERP,
    PLAGES_METEO,
    PROCESSED_DIR,
    RAW_DIR,
    RETIRER_ABERRANTS,
    SITE,
    TROU_INTERP_H,
    ZERO_H,
)


def runs(masque: pd.Series) -> pd.Series:
    """Pour chaque heure où masque est True : longueur de la série consécutive de True."""
    groupe = (masque != masque.shift()).cumsum()
    return masque.groupby(groupe).transform("sum") * masque


def plus_long_trou(serie: pd.Series) -> int:
    """Plus longue suite d'heures manquantes consécutives."""
    val = runs(serie.isna()).max()
    return int(val) if pd.notna(val) else 0


def verifier_index_horaire(df: pd.DataFrame) -> None:
    """Vérifie que l'index temporel est trié, unique et horaire continu."""
    attendu = pd.date_range(df.index.min(), df.index.max(), freq="h")
    assert df.index.is_monotonic_increasing, "Index temporel non trié."
    assert df.index.is_unique, "Doublons dans l'index temporel."
    assert len(attendu.difference(df.index)) == 0, "Heures manquantes dans l'index."


def masques_simples(X: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Détecte négatifs, zéros consécutifs et plateaux figés (hors faible résolution)."""
    negatif = X < 0
    zeros_long = (X == 0).apply(runs) >= ZERO_H
    fige = ((X.diff() == 0) & (X != 0)).apply(runs) >= FIGE_H
    faible_res = X.nunique() < FIGE_RESOLUTION_MIN
    if faible_res.any():
        fige.loc[:, faible_res] = False
    return negatif, zeros_long, fige


def ecart_robuste(X: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Écart à la médiane glissante centrée par (jour_semaine, heure) et échelle MAD."""
    groupes = [X.index.dayofweek, X.index.hour]
    ref = X.groupby(groupes).transform(
        lambda s: s.rolling(5, center=True, min_periods=3).median()
    )
    ecart = X - ref
    echelle = 1.4826 * ecart.abs().median()
    return ecart, echelle.where(echelle > 0)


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


def nettoyer_electricite(
    X: pd.DataFrame,
    retirer_aberrants: bool = RETIRER_ABERRANTS,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, pd.DataFrame]]:
    """Applique les règles de nettoyage électricité (notebook 03)."""
    verifier_index_horaire(X)
    negatif, zeros_long, fige = masques_simples(X)
    ecart, echelle = ecart_robuste(X.mask(negatif | zeros_long | fige))
    aberrant = ecart.abs() > K_ABERRANTS * echelle

    masque_retrait = negatif | zeros_long | fige
    if retirer_aberrants:
        masque_retrait = masque_retrait | aberrant

    Xc = X.mask(masque_retrait)
    Xf, imputed = interpoler_petits_trous(Xc, TROU_INTERP_H)
    masques = {
        "negatif": negatif,
        "zeros_long": zeros_long,
        "fige": fige,
        "aberrant": aberrant,
    }
    return Xf, imputed, masques


def nettoyer_meteo(w_raw: pd.DataFrame, index_cible: pd.DatetimeIndex) -> pd.DataFrame:
    """Filtre, nettoie et interpole les variables météo sur l'index cible."""
    w = w_raw.copy()
    if "site_id" in w.columns and SITE is not None:
        w = w[w["site_id"] == SITE].drop(columns=["site_id"])

    w = w.drop_duplicates("timestamp").set_index("timestamp").sort_index()
    w = w.reindex(index_cible)
    w.index.name = "timestamp"

    for col in ("precipDepth1HR", "precipDepth6HR"):
        if col in w.columns:
            w[col] = w[col].where(w[col] != -1, 0.0)

    cols_plage = [c for c in PLAGES_METEO if c in w.columns]
    hors = pd.DataFrame(
        {c: (w[c] < PLAGES_METEO[c][0]) | (w[c] > PLAGES_METEO[c][1]) for c in cols_plage},
        index=w.index,
    )
    w = w.mask(hors)

    pct_meteo = w.isna().mean() * 100
    gardees = pct_meteo[pct_meteo <= METEO_MAX_NAN].index.tolist()
    a_interpoler = [c for c in gardees if c not in METEO_SANS_INTERP]

    w_f = w[gardees].copy()
    if a_interpoler:
        w_interp, _ = interpoler_petits_trous(w_f[a_interpoler], METEO_INTERP_H)
        w_f[a_interpoler] = w_interp

    return w_f


def _en_long(df: pd.DataFrame, nom_colonne: str) -> pd.DataFrame:
    return df.reset_index().melt(
        id_vars="timestamp", var_name="building_id", value_name=nom_colonne
    )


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

    if sauvegarder:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        long_df.to_parquet(PROCESSED_DIR / "bdg2_elec_clean.parquet", index=False)

    return long_df


def ajouter_variables_temporelles(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les variables calendaires et la consommation surfacique (notebook 04)."""
    out = df.copy()
    ts = pd.to_datetime(out["timestamp"])
    out["annee"] = ts.dt.year
    out["mois"] = ts.dt.month
    out["jour_sem"] = ts.dt.dayofweek
    out["heure"] = ts.dt.hour
    if "sqm" in out.columns:
        out["kwh_m2"] = out["kwh"] / out["sqm"]
    return out


def masque_lignes_evaluables(df: pd.DataFrame) -> pd.Series:
    """Retourne True pour les lignes non manquantes et non interpolées (notebook 04)."""
    return df["kwh"].notna() & (~df["kwh_imputed"].astype(bool))


def retards_disponibles_lendemain(
    retards: list[int],
    heure_production: int = 11,
) -> pd.DataFrame:
    """Indique pour chaque retard L et chaque heure cible (0..23) du lendemain s'il est disponible."""
    heures_cibles = np.arange(24)
    return pd.DataFrame(
        {lag: lag >= 25 + heures_cibles - heure_production for lag in retards},
        index=heures_cibles,
    )