"""Trace chaque entraînement dans MLflow."""
import hashlib
import os
from pathlib import Path

import mlflow


def data_hash(path: Path) -> str:
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def log_run(params: dict, metrics: dict, data_path: Path, model_path: Path) -> str:
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("maintai")
    with mlflow.start_run() as run:
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tag("data_md5", data_hash(data_path))
        mlflow.log_artifact(str(model_path))
    return run.info.run_id
