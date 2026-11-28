"""Chargement, sélection, nettoyage et assemblage des données BDG2 (électricité horaire)."""
from __future__ import annotations
 
import numpy as np
import pandas as pd
 
from projet.monprojet import config

COLONNES_IDENTITE = ["building_id", "site_id", "primaryspaceusage", "sqm"]

 
# --------------------------------------------------------------------- utilitaires
def runs(masque: pd.Series) -> pd.Series:
    """Pour chaque heure True : longueur de la série de True qui la contient (0 sinon)."""
    groupe = (masque != masque.shift()).cumsum()
    return masque.groupby(groupe).transform("sum") * masque
 
 
def plus_long_trou(serie: pd.Series) -> int:
    """Plus longue suite d'heures manquantes consécutives."""
    return int(runs(serie.isna()).max())
 
 
# --------------------------------------------------------------------------- lecture
def lire_metadata() -> pd.DataFrame:
    return pd.read_csv(config.RAW / "metadata.csv")
 
 
def lire_electricite(fichier: str = "electricity.csv", colonnes: list[str] | None = None) -> pd.DataFrame:
    """Lit l'électricité (format large). `colonnes` limite la lecture aux bâtiments voulus."""
    usecols = None if colonnes is None else ["timestamp", *colonnes]
    return pd.read_csv(config.RAW / fichier, usecols=usecols, parse_dates=["timestamp"], index_col="timestamp")
 
 
def lire_meteo(site: str) -> pd.DataFrame:
    meteo = pd.read_csv(config.RAW / "weather.csv", parse_dates=["timestamp"])
    return meteo[meteo["site_id"] == site]
 
 
# ------------------------------------------------------------------------- sélection
def qualite_batiments(elec: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """Qualité de chaque bâtiment (NaN, trous, zéros, négatifs, consommation) + métadonnées."""
    colonnes = elec.columns.intersection(meta["building_id"])
    m = meta.drop_duplicates("building_id").set_index("building_id").loc[colonnes].copy()
    m.index.name = "building_id"
    m["pct_nan"] = elec[colonnes].isna().mean() * 100
    m["plus_long_trou_h"] = elec[colonnes].apply(plus_long_trou)
    m["pct_zeros"] = (elec[colonnes] == 0).mean() * 100
    m["nb_negatifs"] = (elec[colonnes] < 0).sum()
    m["kwh_moyen"] = elec[colonnes].mean()
    m["kwh_par_m2"] = m["kwh_moyen"] / m["sqm"]
    return m
 
 
def filtrer_candidats(qualite: pd.DataFrame, site: str, sel: config.Selection = config.SELECTION,
                      usages_exclus: list[str] | None = None) -> pd.DataFrame:
    """Applique les filtres de sélection aux bâtiments d'un site (voir l'entonnoir du notebook 02)."""
    c = qualite[qualite["site_id"] == site]
    c = c[c["primaryspaceusage"].notna() & ~c["primaryspaceusage"].isin(usages_exclus or [])]
    c = c[(c["pct_nan"] <= sel.max_nan_pct) & (c["plus_long_trou_h"] <= sel.max_trou_h) & (c["pct_zeros"] <= sel.max_zeros_pct)]
    c = c[(c["kwh_moyen"] > 0) & c["sqm"].notna() & (c["sqm"] > 0)]
    effectifs = c["primaryspaceusage"].value_counts()
    return c[c["primaryspaceusage"].map(effectifs) >= sel.min_candidats_usage]
 
 
def tirage_stratifie(candidats: pd.DataFrame, n: int, min_par_usage: int, graine: int = config.GRAINE) -> list[str]:
    """Tire n bâtiments au hasard (graine fixe), avec au moins `min_par_usage` par usage."""
    rng = np.random.default_rng(graine)
    choisis: list[str] = []
    for _, groupe in candidats.groupby("primaryspaceusage"):
        k = min(min_par_usage, len(groupe))
        choisis += rng.choice(groupe.index.to_numpy(), size=k, replace=False).tolist()
    if len(choisis) > n:
        raise ValueError(f"{len(choisis)} bâtiments réservés pour {n} : baisser min_par_usage.")
    reste = candidats.index.difference(choisis).to_numpy()
    if len(reste) < n - len(choisis):
        raise ValueError(f"Seulement {len(candidats)} candidats pour {n} bâtiments.")
    choisis += rng.choice(reste, size=n - len(choisis), replace=False).tolist()
    return sorted(choisis)
 
 
# -------------------------------------------------------------------------- nettoyage
def ecart_robuste(X: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Écart à la médiane glissante (même heure, même jour de semaine, ± 2 semaines) et échelle MAD."""
    g = [X.index.dayofweek, X.index.hour]
    ref = X.groupby(g).transform(lambda s: s.rolling(5, center=True, min_periods=3).median())
    ecart = X - ref
    echelle = 1.4826 * ecart.abs().median()
    return ecart, echelle.where(echelle > 0)  # échelle nulle : pas de détection
 
 
def detecter_suspects(X: pd.DataFrame, zero_h: int, fige_h: int, k: float) -> dict[str, pd.DataFrame]:
    """Masques (True = valeur suspecte) : négatifs, zéros longs, valeurs figées, aberrants."""
    negatif = X < 0
    zeros_longs = (X == 0).apply(runs) >= zero_h
    figes = ((X.diff() == 0) & (X != 0)).apply(runs) >= fige_h
    ecart, echelle = ecart_robuste(X.mask(negatif | zeros_longs | figes))
    aberrants = ecart.abs() > k * echelle
    return {"negatifs": negatif, "zeros_longs": zeros_longs, "figes": figes, "aberrants": aberrants}
 
 
def interpoler_petits_trous(df: pd.DataFrame, max_h: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Interpole seulement les trous de longueur <= max_h ; renvoie les données et le masque des valeurs interpolées."""
    longueur = df.isna().apply(runs)
    a_remplir = df.isna() & (longueur <= max_h)
    interpole = df.interpolate(method="time", limit_area="inside")
    return df.where(~a_remplir, interpole), a_remplir & interpole.notna()
 
 
def nettoyer_electricite(X: pd.DataFrame, seuils: config.Seuils = config.SEUILS):
    """Renvoie (données nettoyées, masque des valeurs interpolées, masques de détection)."""
    masques = detecter_suspects(X, seuils.zero_h, seuils.fige_h, seuils.k)
    suspect = None
    for m in masques.values():
        suspect = m if suspect is None else suspect | m
    nettoye, interpole = interpoler_petits_trous(X.mask(suspect), seuils.trou_interp_h)
    return nettoye, interpole, masques
 
 
def nettoyer_valeurs_meteo(w: pd.DataFrame) -> pd.DataFrame:
    """Précipitation -1 (« trace », hypothèse) -> 0 ; valeurs hors plage plausible -> NaN."""
    w = w.copy()
    for col in ("precipDepth1HR", "precipDepth6HR"):
        if col in w:
            w[col] = w[col].where(w[col] != -1, 0.0)
    hors = pd.DataFrame({c: (w[c] < lo) | (w[c] > hi) for c, (lo, hi) in config.PLAGES_METEO.items() if c in w})
    return w.mask(hors)
 
 
def preparer_meteo(meteo: pd.DataFrame, index: pd.DatetimeIndex, seuils: config.Seuils = config.SEUILS) -> pd.DataFrame:
    """Aligne la météo du site sur l'index des compteurs, nettoie les valeurs, écarte les variables trop vides, interpole les petits trous."""
    w = (meteo.drop_duplicates("timestamp").set_index("timestamp").sort_index()
         .drop(columns=["site_id"], errors="ignore").reindex(index))
    w.index.name = "timestamp"
    w = nettoyer_valeurs_meteo(w)
    pct_nan = w.isna().mean() * 100
    gardees = pct_nan[pct_nan <= seuils.meteo_max_nan].index.tolist()
    return interpoler_petits_trous(w[gardees], seuils.meteo_interp_h)[0]
 
 
# -------------------------------------------------------------------------- assemblage
def en_long(df: pd.DataFrame, nom: str) -> pd.DataFrame:
    return df.reset_index().melt(id_vars="timestamp", var_name="building_id", value_name=nom)
 
 
def construire_jeu(batiments: list[str] | None = None, site: str | None = None,
                   seuils: config.Seuils = config.SEUILS) -> pd.DataFrame:
    """Jeu final au format long : une ligne par bâtiment et par heure (kwh nettoyé, kwh_imputed, kwh_raw, météo)."""
    batiments, site = batiments or config.BATIMENTS, site or config.SITE
    if not batiments or not site:
        raise ValueError("Renseigner SITE et BATIMENTS dans config.py (résultats du notebook 02).")
    meta = lire_metadata()
    identite = meta.loc[meta["building_id"].isin(batiments), COLONNES_IDENTITE]
    brut = lire_electricite("electricity.csv", batiments)
    nettoye, interpole, _ = nettoyer_electricite(brut, seuils)
    meteo = preparer_meteo(lire_meteo(site), brut.index, seuils)
    jeu = (en_long(nettoye, "kwh")
           .merge(en_long(interpole.astype(bool), "kwh_imputed"), on=["timestamp", "building_id"])
           .merge(en_long(brut, "kwh_raw"), on=["timestamp", "building_id"])
           .merge(identite, on="building_id", how="left")
           .merge(meteo.reset_index(), on="timestamp", how="left")
           .sort_values(["building_id", "timestamp"]).reset_index(drop=True))
    jeu["kwh_imputed"] = jeu["kwh_imputed"].astype(bool)
    return jeu
 
 
def sauvegarder_jeu(jeu: pd.DataFrame, chemin=config.FICHIER_JEU) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    jeu.to_parquet(chemin, index=False)
 
 
def charger_jeu(chemin=config.FICHIER_JEU) -> pd.DataFrame:
    return pd.read_parquet(chemin)
 
 
def decouper_chrono(jeu: pd.DataFrame, date_test: str = "2017-01-01") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Découpage chronologique : entraînement avant `date_test`, test à partir de `date_test`."""
    avant = jeu["timestamp"] < pd.Timestamp(date_test)
    return jeu[avant], jeu[~avant]
 
 
if __name__ == "__main__":
    jeu = construire_jeu()
    sauvegarder_jeu(jeu)
    print(f"{len(jeu):,} lignes · {jeu['building_id'].nunique()} bâtiments -> {config.FICHIER_JEU}")
