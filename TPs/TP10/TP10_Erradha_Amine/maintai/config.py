"""Paramètres du projet, surchargeables par variables d'environnement."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(os.getenv("MAINTAI_HOME", Path.cwd()))
FEATURES = ["temperature_c", "vibration_mm_s", "load_pct", "runtime_hours"]
TARGET = "failure"
SEED = 42


@dataclass(frozen=True)
class Settings:
    data_path: Path
    models_dir: Path
    threshold: float
    api_key: str | None
    cors_origins: list[str]
    admin_key: str | None
    corpus_dir: Path

    @property
    def model_path(self) -> Path:
        return self.models_dir / "model.joblib"

    @property
    def info_path(self) -> Path:
        return self.models_dir / "model_info.json"

    @property
    def metrics_path(self) -> Path:
        return self.models_dir / "metrics.json"


def get_settings() -> Settings:
    return Settings(
        data_path=Path(os.getenv("MAINTAI_DATA_PATH", ROOT / "data" / "sensors.csv")),
        models_dir=Path(os.getenv("MAINTAI_MODELS_DIR", ROOT / "models")),
        threshold=float(os.getenv("MAINTAI_THRESHOLD", "0.14")),
        admin_key=os.getenv("MAINTAI_ADMIN_KEY") or None,
        corpus_dir=Path(os.getenv("MAINTAI_CORPUS_DIR", ROOT / "corpus")),
        api_key=os.getenv("MAINTAI_API_KEY") or None,
        cors_origins=[o.strip() for o in os.getenv(
            "MAINTAI_CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500").split(",")],
    )
