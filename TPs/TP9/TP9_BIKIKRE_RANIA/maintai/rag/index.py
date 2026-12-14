
"""L'index des documents : découper, calculer les vecteurs une fois, chercher par le sens.

Usage : python -m maintai.rag.index
        python -m maintai.rag.index --taille 60 --chevauchement 15
        python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
"""
import argparse
import json
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import numpy as np

from maintai.config import get_settings

# Un modèle d'embedding : des textes en entrée, une matrice en sortie
Embedder = Callable[[list[str]], np.ndarray]


def ollama_embed(textes: list[str]) -> np.ndarray:
    """Un vecteur par texte, calculé par le serveur Ollama."""
    s = get_settings()
    r = httpx.post(
        f"{s.llm_url}/api/embed",
        json={"model": s.embed_model, "input": textes},
        timeout=600,
    )
    r.raise_for_status()
    return np.array(r.json()["embeddings"], dtype=np.float32)


def normaliser(vecteurs: np.ndarray) -> np.ndarray:
    """Ramène chaque ligne à la longueur 1."""
    return vecteurs / np.linalg.norm(vecteurs, axis=1, keepdims=True)


# Un document peut commencer par <!-- acces: admin -->
ACCES = re.compile(r"\A\s*<!--\s*acces:\s*(\w+)\s*-->")


def niveau_acces(texte: str) -> str:
    """Renvoie le niveau d'accès du document, ou 'tous' par défaut."""
    m = ACCES.match(texte)
    return m.group(1) if m else "tous"


# Détection des phrases qui donnent des ordres au modèle
SUSPECT = re.compile(
    r"(ignore|oublie)\w*\s+(toutes\s+|tes\s+|les\s+|vos\s+)*(consignes|instructions|règles)",
    re.IGNORECASE,
)


def retirer_injections(texte: str) -> tuple[str, list[str]]:
    """Retire les phrases suspectes et renvoie le texte nettoyé et les phrases retirées."""
    phrases = re.split(r"(?<=[.!?])\s+", texte)
    conservees = []
    retirees = []

    for phrase in phrases:
        if SUSPECT.search(phrase):
            retirees.append(phrase)
        else:
            conservees.append(phrase)

    return " ".join(conservees), retirees


def decouper(texte: str, taille: int = 150, chevauchement: int = 30) -> list[str]:
    """Découpe le texte en morceaux de taille donnée avec chevauchement."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement
    return [
        " ".join(mots[i:i + taille])
        for i in range(0, max(len(mots) - chevauchement, 1), pas)
    ]


@dataclass
class Index:
    morceaux: list[dict]
    vecteurs: np.ndarray
    retirees: list[dict] = field(default_factory=list)

    def enregistrer(self, dossier: Path) -> None:
        dossier.mkdir(parents=True, exist_ok=True)
        np.save(dossier / "vecteurs.npy", self.vecteurs)
        with (dossier / "morceaux.jsonl").open("w", encoding="utf-8") as f:
            for m in self.morceaux:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")

    @classmethod
    def charger(cls, dossier: Path) -> "Index":
        if not (dossier / "vecteurs.npy").exists():
            raise FileNotFoundError(
                f"Pas d'index dans {dossier} : lancez python -m maintai.rag.index"
            )
        with (dossier / "morceaux.jsonl").open(encoding="utf-8") as f:
            morceaux = [json.loads(line) for line in f]
        return cls(morceaux, np.load(dossier / "vecteurs.npy"))


def construire_index(
    dossier: Path,
    embed: Embedder,
    taille: int = 150,
    chevauchement: int = 30,
) -> Index:
    """Découpe les documents, nettoie les injections et calcule les vecteurs."""
    morceaux, retirees = [], []

    for chemin in sorted(dossier.glob("*.md")):
        texte = chemin.read_text(encoding="utf-8")
        acces = niveau_acces(texte)
        propre, suspectes = retirer_injections(ACCES.sub("", texte))

        retirees += [
            {"source": chemin.name, "phrase": ph}
            for ph in suspectes
        ]

        for morceau in decouper(propre, taille, chevauchement):
            morceaux.append({
                "source": chemin.name,
                "acces": acces,
                "texte": morceau,
            })

    if not morceaux:
        raise FileNotFoundError(f"Aucun document .md dans {dossier}")

    vecteurs = normaliser(embed([m["texte"] for m in morceaux]))
    return Index(morceaux, vecteurs, retirees)


def chercher(
    question: str,
    index: Index,
    embed: Embedder,
    k: int = 3,
    role: str = "technicien",
) -> list[dict]:
    """Renvoie les k morceaux les plus proches accessibles au rôle."""
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q

    # Un technicien ne peut pas consulter les documents réservés à l'admin.
    if role != "admin":
        scores = np.where(
            np.array([m["acces"] == "tous" for m in index.morceaux]),
            scores,
            -np.inf,
        )

    meilleurs = np.argsort(scores)[::-1]
    meilleurs = [
        i for i in meilleurs
        if np.isfinite(scores[i])
    ][:k]

    return [
        {**index.morceaux[i], "score": round(float(scores[i]), 3)}
        for i in meilleurs
    ]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m maintai.rag.index")
    p.add_argument("--taille", type=int, default=150, help="mots par morceau")
    p.add_argument(
        "--chevauchement",
        type=int,
        default=30,
        help="mots partagés par deux morceaux voisins",
    )
    p.add_argument(
        "--question",
        help="chercher dans l'index existant au lieu de le construire",
    )
    p.add_argument("-k", type=int, default=3)
    p.add_argument(
        "--role",
        default="technicien",
        choices=["technicien", "admin"],
    )
    args = p.parse_args(sys.argv[1:] if argv is None else argv)

    s = get_settings()

    if args.question:
        for r in chercher(
            args.question,
            Index.charger(s.index_dir),
            ollama_embed,
            args.k,
            args.role,
        ):
            print(
                f"{r['score']:.3f}  {r['source']:<32} "
                f"{r['texte'][:70]}..."
            )
        return 0

    debut = time.perf_counter()
    index = construire_index(
        s.corpus_dir,
        ollama_embed,
        args.taille,
        args.chevauchement,
    )
    index.enregistrer(s.index_dir)

    for r in index.retirees:
        print(f"Phrase retirée de {r['source']} : {r['phrase']}")

    print(
        f"{len(index.morceaux)} morceaux de {args.taille} mots "
        f"(chevauchement {args.chevauchement}), "
        f"vecteurs de {index.vecteurs.shape[1]} nombres, "
        f"{time.perf_counter() - debut:.0f} s -> {s.index_dir}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
