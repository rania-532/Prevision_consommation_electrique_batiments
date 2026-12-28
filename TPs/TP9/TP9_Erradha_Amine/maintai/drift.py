"""Dérive des données : indice de stabilité de population (PSI)."""
import numpy as np
import pandas as pd

from maintai.config import FEATURES


def psi(reference, current, bins: int = 10) -> float:
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    p = np.histogram(reference, edges)[0] / len(reference)
    q = np.histogram(current, edges)[0] / len(current)
    p, q = np.clip(p, 1e-4, None), np.clip(q, 1e-4, None)
    return float(np.sum((q - p) * np.log(q / p)))


def report(reference: pd.DataFrame, current: pd.DataFrame, limit: float = 0.2) -> dict:
    values = {f: round(psi(reference[f], current[f]), 3) for f in FEATURES}
    return {"psi": values, "drifted": [f for f, v in values.items() if v > limit]}
