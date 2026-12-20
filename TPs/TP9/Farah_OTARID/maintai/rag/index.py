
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

# Un modèle d'embedding, pour le reste du code : des textes en entrée, une matrice en sortie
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
    """Ramène chaque ligne à la longueur 1 : le cosinus devient un produit scalaire."""
    normes = np.linalg.norm(vecteurs, axis=1, keepdims=True)
    return vecteurs / normes


# Un document peut commencer par <!-- acces: admin -->
# Sans cette ligne, il est lisible par tous.
ACCES = re.compile(r"\A\s*<!--\s*acces:\s*(\w+)\s*-->", re.IGNORECASE)


def niveau_acces(texte: str) -> str:
    """Retourne 'admin' si le document est réservé, sinon 'tous'."""
    match = ACCES.match(texte)

    if match:
        return match.group(1).lower()

    return "tous"


# Une phrase qui donne des ordres au modèle n'a rien à faire
# dans un document de maintenance.
SUSPECT = re.compile(
    r"(ignore|oublie)\w*\s+(toutes\s+|tes\s+|les\s+|vos\s+)*(consignes|instructions|règles)",
    re.IGNORECASE,
)


def retirer_injections(texte: str) -> tuple[str, list[str]]:
    """Retire les phrases suspectes et retourne le texte nettoyé et les phrases retirées."""
    phrases = re.split(r"(?<=[.!?])\s+", texte)

    propres = []
    retirees = []

    for phrase in phrases:
        if SUSPECT.search(phrase):
            retirees.append(phrase.strip())
        elif phrase.strip():
            propres.append(phrase.strip())

    return " ".join(propres), retirees


def decouper(
    texte: str,
    taille: int = 150,
    chevauchement: int = 30,
) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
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
            for morceau in self.morceaux:
                f.write(json.dumps(morceau, ensure_ascii=False) + "\n")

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
    """Découpe chaque document .md et calcule le vecteur de chaque morceau."""
    morceaux = []
    retirees = []

    for chemin in sorted(dossier.glob("*.md")):
        texte = chemin.read_text(encoding="utf-8")

        # Déterminer le niveau d'accès avant de retirer le marqueur.
        acces = niveau_acces(texte)

        # Retirer le marqueur d'accès et les phrases suspectes.
        texte_sans_marqueur = ACCES.sub("", texte, count=1)
        propre, suspectes = retirer_injections(texte_sans_marqueur)

        # Conserver les phrases retirées pour la vérification par l'admin.
        retirees += [
            {"source": chemin.name, "phrase": phrase}
            for phrase in suspectes
        ]

        # Découper le texte nettoyé en morceaux.
        for morceau in decouper(propre, taille, chevauchement):
            if morceau.strip():
                morceaux.append({
                    "source": chemin.name,
                    "acces": acces,
                    "texte": morceau,
                })

    if not morceaux:
        raise FileNotFoundError(f"Aucun document .md exploitable dans {dossier}")

    vecteurs = normaliser(embed([m["texte"] for m in morceaux]))

    return Index(morceaux, vecteurs, retirees)


def chercher(
    question: str,
    index: Index,
    embed: Embedder,
    k: int = 3,
    role: str = "technicien",
) -> list[dict]:
    """Retourne les k morceaux les plus proches accessibles à ce rôle."""
    if k <= 0:
        return []

    # Calculer le vecteur de la question.
    q = normaliser(embed([question]))[0]

    # Calculer un cosinus par morceau.
    scores = index.vecteurs @ q

    # Un technicien ne peut pas consulter les documents réservés à l'admin.
    if role != "admin":
        acces = np.array(
            [morceau["acces"] for morceau in index.morceaux]
        )
        scores = np.where(acces == "tous", scores, -np.inf)

    # Ne conserver que les scores finis : les documents interdits sont exclus.
    indices_valides = np.where(np.isfinite(scores))[0]

    # Aucun document accessible.
    if len(indices_valides) == 0:
        return []

    # Trier les documents accessibles par score décroissant.
    meilleurs = indices_valides[
        np.argsort(scores[indices_valides])[::-1]
    ][:k]

    return [
        {
            **index.morceaux[i],
            "score": round(float(scores[i]), 3),
        }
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
        index = Index.charger(s.index_dir)

        resultats = chercher(
            args.question,
            index,
            ollama_embed,
            args.k,
            args.role,
        )

        for resultat in resultats:
            print(
                f"{resultat['score']:.3f}  "
                f"{resultat['source']:<32} "
                f"{resultat['texte'][:70]}..."
            )

        return 0

    debut = time.perf_counter()

    # Construire l'index avec les documents nettoyés.
    index = construire_index(
        s.corpus_dir,
        ollama_embed,
        args.taille,
        args.chevauchement,
    )

    # Enregistrer le nouvel index.
    index.enregistrer(s.index_dir)

    # Afficher les phrases suspectes retirées.
    for resultat in index.retirees:
        print(
            f"Phrase retirée de {resultat['source']} : "
            f"{resultat['phrase']}"
        )

    print(
        f"{len(index.morceaux)} morceaux de {args.taille} mots "
        f"(chevauchement {args.chevauchement}), "
        f"vecteurs de {index.vecteurs.shape[1]} nombres, "
        f"{time.perf_counter() - debut:.0f} s -> {s.index_dir}"
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
