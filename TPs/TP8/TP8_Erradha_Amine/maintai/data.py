"""Chargement, contrôle des colonnes et découpage stratifié."""
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from maintai.config import FEATURES, SEED, TARGET


def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in [*FEATURES, TARGET] if c not in df.columns]
    if missing:
        raise ValueError(f"Colonnes manquantes dans {path} : {missing}")
    return df


def split(df: pd.DataFrame, test_size: float = 0.2):
    return train_test_split(df[FEATURES], df[TARGET], test_size=test_size,
                            stratify=df[TARGET], random_state=SEED)
