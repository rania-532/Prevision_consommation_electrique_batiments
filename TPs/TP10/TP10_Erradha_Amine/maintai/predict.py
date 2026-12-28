"""Chargement du modèle sauvegardé et prédiction."""
import json

import joblib
import pandas as pd

from maintai.config import Settings


class Predictor:
    def __init__(self, settings: Settings):
        """Lève FileNotFoundError si le modèle n'a pas été entraîné."""
        self.model = joblib.load(settings.model_path)
        info = json.loads(settings.info_path.read_text(encoding="utf-8"))
        self.features = info["features"]
        self.threshold = info["threshold"]
        self.version = info["trained_at"]

    def predict(self, reading: dict) -> dict:
        row = pd.DataFrame([reading], columns=self.features)
        proba = float(self.model.predict_proba(row)[0, 1])
        return {"failure_probability": round(proba, 4), "alert": proba >= self.threshold,
                "threshold": self.threshold, "model_version": self.version}
