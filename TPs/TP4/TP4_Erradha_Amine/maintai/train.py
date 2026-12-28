"""Entraîne, compare à une baseline et sauvegarde. Usage : python -m maintai.train"""
import json
from datetime import UTC, datetime

import joblib
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from maintai.config import FEATURES, TARGET, get_settings
from maintai.data import load_data, split


def scores(y_true, y_pred) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 3),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 3),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 3),
    }


def main() -> dict:
    s = get_settings()
    X_train, X_test, y_train, y_test = split(load_data(s.data_path))
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    model.fit(X_train, y_train)
    baseline = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
    proba = model.predict_proba(X_test)[:, 1]
    metrics = {
        "model": {**scores(y_test, proba >= s.threshold), "threshold": s.threshold},
        "baseline": scores(y_test, baseline.predict(X_test)),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }
    s.models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, s.model_path)
    info = {"features": FEATURES, "target": TARGET, "threshold": s.threshold,
            "trained_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sklearn_version": sklearn.__version__}
    s.info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    s.metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    main()
