"""Contribution de chaque variable : coefficient x valeur centrée réduite."""
import pandas as pd


def explain(model, reading: dict, features: list[str]) -> dict:
    scaler, clf = model[0], model[-1]
    scaled = scaler.transform(pd.DataFrame([reading], columns=features))[0]
    return {"base": float(clf.intercept_[0]),
            "contributions": dict(zip(features, (clf.coef_[0] * scaled).tolist(), strict=True))}
