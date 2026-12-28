"""Commande maintai-predict : prédiction à partir d'un fichier JSON."""
import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from maintai.api.schemas import SensorReading
from maintai.config import get_settings
from maintai.predict import Predictor


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="maintai-predict")
    parser.add_argument("releve", type=Path, help="fichier JSON d'un relevé")
    args = parser.parse_args(argv)
    try:
        reading = SensorReading.model_validate_json(args.releve.read_text(encoding="utf-8"))
        result = Predictor(get_settings()).predict(reading.model_dump())
    except (OSError, ValidationError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0
