"""Point d'entrée MLflow indépendant de l'entraînement historique.

Ce module réutilise les fabriques, les colonnes et la fonction d'évaluation
existantes. Il ne modifie pas le comportement de ``monprojet.train``.
"""
from __future__ import annotations

import argparse
import os

import mlflow
import mlflow.sklearn
import pandas as pd

from .data import charger_jeu_prepare, decouper, masque_lignes_communes
from .train import MODELES, evaluer


def suivre_experiences(test_final: bool = False) -> None:
    """Entraîne les modèles existants et enregistre leurs résultats dans MLflow."""
    df = charger_jeu_prepare()
    df = df[masque_lignes_communes(df)]
    train, validation, test = decouper(df)
    apprentissage = pd.concat([train, validation]) if test_final else train
    cible = test if test_final else validation
    split = "test_final" if test_final else "validation"

    mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "prevision-batiments"))

    for nom, fabrique, colonnes in MODELES:
        with mlflow.start_run(run_name=f"{nom}-{split}"):
            modele = fabrique()
            mlflow.log_param("modele", nom)
            mlflow.log_param("split", split)
            mlflow.log_param("colonnes", ",".join(colonnes))
            if hasattr(modele, "get_params"):
                mlflow.log_params({f"model_{k}": str(v) for k, v in modele.get_params().items()})

            modele.fit(apprentissage[colonnes], apprentissage["kwh"])
            predictions = pd.Series(modele.predict(cible[colonnes]), index=cible.index)
            metriques = evaluer(cible["kwh"], {nom: predictions}).iloc[0]
            mlflow.log_metrics({cle: float(valeur) for cle, valeur in metriques.items()})
            mlflow.sklearn.log_model(modele, artifact_path="modele")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--test",
        action="store_true",
        help="utilise le découpage final 2017 au lieu de la validation",
    )
    args = parser.parse_args()
    suivre_experiences(test_final=args.test)


if __name__ == "__main__":
    main()

