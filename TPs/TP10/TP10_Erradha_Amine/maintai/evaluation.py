"""Choix du seuil par le coût. Usage : python -m maintai.evaluation"""
import joblib
import numpy as np
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import cross_val_predict

from maintai.config import get_settings
from maintai.data import load_data, split

COST_MISSED, COST_FALSE_ALARM = 10_000, 1_500  # DH


def cost(y, proba, threshold: float) -> int:
    _, fp, fn, _ = confusion_matrix(y, proba >= threshold, labels=[0, 1]).ravel()
    return int(fn * COST_MISSED + fp * COST_FALSE_ALARM)


def best_threshold(y, proba) -> float:
    grid = np.round(np.arange(0.05, 0.96, 0.01), 2)
    return float(min(grid, key=lambda t: cost(y, proba, t)))


def main() -> None:
    s = get_settings()
    X_train, X_test, y_train, y_test = split(load_data(s.data_path))
    model = joblib.load(s.model_path)
    # le seuil est choisi sur l'entraînement (validation croisée), puis mesuré sur le test
    chosen = best_threshold(y_train, cross_val_predict(
        model, X_train, y_train, cv=5, method="predict_proba")[:, 1])
    proba = model.predict_proba(X_test)[:, 1]
    for t in sorted({chosen, 0.3, 0.5}):
        print(f"seuil {t:.2f} : coût test {cost(y_test, proba, t)} DH")
    print(f"seuil retenu : {chosen:.2f}")


if __name__ == "__main__":
    main()
