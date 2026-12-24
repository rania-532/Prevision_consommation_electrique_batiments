"""Expliquer le modèle : ce qui compte en général, et ce qui a compté pour un relevé.

Usage : python -m maintai.explain
"""
import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from maintai.config import FEATURES, SEED, get_settings
from maintai.data import load_data, split


def importance_globale(model) -> dict[str, float]:
    """Les coefficients : variables standardisées, donc comparables entre eux."""
    coefs = model.named_steps["clf"].coef_[0]
    return {nom: float(c) for nom, c in zip(FEATURES, coefs, strict=True)}


def importance_permutation(model, X, y, n_repeats: int = 10) -> dict[str, float]:
    """La baisse moyenne de l'AUC quand on mélange une colonne ; marche pour tout modèle."""
    r = permutation_importance(model, X, y, scoring="roc_auc", n_repeats=n_repeats, random_state=SEED)
    return {nom: float(v) for nom, v in zip(X.columns, r.importances_mean, strict=True)}


def contributions(model, releve: dict) -> dict:
    """Décompose le logit d'un relevé : base (machine moyenne) + une contribution par variable."""
    X = pd.DataFrame([releve])[FEATURES]
    clf = model.named_steps["clf"]
    parts = clf.coef_[0] * model.named_steps["scale"].transform(X)[0]
    base = float(clf.intercept_[0])
    logit = base + float(parts.sum())
    triees = sorted(zip(FEATURES, parts, strict=True), key=lambda c: abs(c[1]), reverse=True)
    return {
        "probabilite": round(float(1 / (1 + np.exp(-logit))), 4),
        "logit": round(logit, 4),
        "base": round(base, 4),
        "contributions": {nom: round(float(v), 4) for nom, v in triees},
    }


def main() -> None:
    s = get_settings()
    model = joblib.load(s.model_path)
    _, X_test, _, y_test = split(load_data(s.data_path))
    coefs, perm = importance_globale(model), importance_permutation(model, X_test, y_test)
    print(f"{'variable':<16} {'coefficient':>11} {'permutation (AUC)':>18}")
    for nom in sorted(FEATURES, key=lambda f: abs(coefs[f]), reverse=True):
        print(f"{nom:<16} {coefs[nom]:11.3f} {perm[nom]:18.3f}")


if __name__ == "__main__":
    main()
