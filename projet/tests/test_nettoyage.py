import pandas as pd
import pytest

from monprojet.config import BATIMENTS, PROCESSED_DIR
from monprojet.data import (
    ajouter_variables_temporelles,
    interpoler_petits_trous,
    masque_lignes_evaluables,
    nettoyer_electricite,
    retards_disponibles_lendemain,
    runs,
)


def test_runs_sequences():
    s = pd.Series([False, True, True, True, False, True])
    res = runs(s).tolist()
    assert res == [0, 3, 3, 3, 0, 1]


def test_interpolation_limite_trous():
    idx = pd.date_range("2016-01-01", periods=10, freq="h")
    vals = [10.0, None, None, 13.0, 14.0, None, None, None, None, None]
    df = pd.DataFrame({"b1": vals}, index=idx)
    out, imp = interpoler_petits_trous(df, max_h=3)

    assert imp["b1"].iloc[1:3].all()
    assert pd.notna(out["b1"].iloc[1:3]).all()
    assert out["b1"].iloc[5:10].isna().all()
    assert not imp["b1"].iloc[5:10].any()


def test_nettoyage_conserve_aberrants_par_defaut():
    idx = pd.date_range("2016-01-01", periods=8, freq="h")
    df = pd.DataFrame(
        {"b1": [10.0, 12.0, 11.0, 10000.0, 12.0, 10.0, 11.0, 12.0]},
        index=idx,
    )
    out, imp, _ = nettoyer_electricite(df, retirer_aberrants=False)
    assert out.loc[idx[3], "b1"] == 10000.0
    assert not imp.loc[idx[3], "b1"]


def test_retards_disponibles_lendemain():
    dispo = retards_disponibles_lendemain([24, 48], heure_production=11)
    assert dispo[24].sum() == 11
    assert dispo[48].sum() == 24


@pytest.mark.skipif(
    not (PROCESSED_DIR / "bdg2_elec_clean.parquet").exists(),
    reason="Fichier parquet traité absent (exécuter d'abord la préparation des données).",
)
def test_jeu_parquet_propre():
    long_df = pd.read_parquet(PROCESSED_DIR / "bdg2_elec_clean.parquet")
    assert len(long_df) == len(BATIMENTS) * 17544
    assert not long_df.duplicated(["building_id", "timestamp"]).any()
    assert (long_df["kwh"].dropna() >= 0).all()
    assert long_df.loc[long_df["kwh_imputed"], "kwh"].notna().all()
    assert long_df["site_id"].nunique() == 1
<<<<<<< HEAD
=======
    assert long_df[["sqm", "primaryspaceusage"]].notna().all().all()
>>>>>>> bbf6afa19700fbb493e48cad163d997d157b8164

    enrichi = ajouter_variables_temporelles(long_df)
    valides = masque_lignes_evaluables(enrichi)
    assert valides.mean() > 0.95