"""Mesurer le modèle à chaque seuil, et choisir celui qui coûte le moins cher.

Usage : python -m maintai.evaluation --cout-panne 10000 --cout-alerte 1500
"""
import argparse
import json
import sys

import joblib
import numpy as np

from maintai.config import get_settings
from maintai.data import load_data, split

SEUILS = [round(0.05 * i, 2) for i in range(1, 20)]      # 0,05 ; 0,10 ; ... ; 0,95


def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """vp : pannes annoncées, fp : fausses alertes, fn : pannes ratées, vn : machines saines laissées en paix."""
    panne = np.asarray(y_vrai) == 1
    alerte = np.asarray(proba) >= seuil
    return {
        "vp": int(np.sum(panne & alerte)),
        "fp": int(np.sum(~panne & alerte)),
        "fn": int(np.sum(panne & ~alerte)),
        "vn": int(np.sum(~panne & ~alerte)),
    }


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 ; 0 quand le dénominateur est nul."""
    def ratio(a: int, b: int) -> float:
        return round(a / b, 3) if b else 0.0

    return {
        "rappel": ratio(m["vp"], m["vp"] + m["fn"]),
        "precision": ratio(m["vp"], m["vp"] + m["fp"]),
        "f1": ratio(2 * m["vp"], 2 * m["vp"] + m["fp"] + m["fn"]),
    }


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Seules les erreurs sont comptées : pannes ratées et fausses alertes."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def balayer(y_vrai, proba, cout_panne: float, cout_alerte: float, seuils=SEUILS) -> list[dict]:
    lignes = []
    for seuil in seuils:
        m = matrice_confusion(y_vrai, proba, seuil)
        lignes.append({"seuil": seuil, **m, **metriques(m), "cout": cout(m, cout_panne, cout_alerte)})
    return lignes


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le moins cher ; à coût égal, le seuil le plus haut (moins d'alertes pour l'atelier)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Alerter coûte (1-p)·cout_alerte, se taire coûte p·cout_panne : l'égalité donne ce p."""
    return cout_alerte / (cout_alerte + cout_panne)


def main(argv: list[str] | None = None) -> dict:
    p = argparse.ArgumentParser(prog="python -m maintai.evaluation")
    p.add_argument("--cout-panne", type=float, default=10000, help="coût d'une panne ratée (DH)")
    p.add_argument("--cout-alerte", type=float, default=1500, help="coût d'une fausse alerte (DH)")
    args = p.parse_args(argv or [])
    s = get_settings()
    _, X_test, _, y_test = split(load_data(s.data_path))
    proba = joblib.load(s.model_path).predict_proba(X_test)[:, 1]
    lignes = balayer(y_test, proba, args.cout_panne, args.cout_alerte)
    resultat = {
        "cout_panne": args.cout_panne,
        "cout_alerte": args.cout_alerte,
        "n_test": len(y_test),
        "seuil_theorique": round(seuil_theorique(args.cout_panne, args.cout_alerte), 4),
        "meilleur": meilleur_seuil(lignes),
        "meilleur_f1": max(lignes, key=lambda ligne: ligne["f1"]),
        "lignes": lignes,
    }
    (s.models_dir / "evaluation.json").write_text(json.dumps(resultat, indent=2), encoding="utf-8")
    print("seuil   vp   fp   fn   vn  rappel  précision     f1   coût (DH)")
    for li in lignes:
        marque = " <- le moins cher" if li is resultat["meilleur"] else ""
        print(f"{li['seuil']:5.2f} {li['vp']:4d} {li['fp']:4d} {li['fn']:4d} {li['vn']:4d}  {li['rappel']:6.3f}"
              f"  {li['precision']:9.3f}  {li['f1']:5.3f}  {li['cout']:10.0f}{marque}")
    print(f"Seuil théorique : {resultat['seuil_theorique']:.4f} · meilleur F1 : {resultat['meilleur_f1']['seuil']:.2f}")
    return resultat


if __name__ == "__main__":
    main(sys.argv[1:])
