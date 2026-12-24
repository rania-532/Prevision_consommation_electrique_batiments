"""Index du corpus : lecture des documents, découpage, embeddings et sauvegarde."""

import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import requests

from monprojet.config import (
    ACCES_VALIDES,
    CORPUS_DIR,
    INDEX_DIR,
    MODELE_EMBEDDING,
    OLLAMA_URL,
    TAILLE_MORCEAU,
)

LOT = 8  # petit lot : sans carte graphique, un morceau prend plusieurs secondes
Embedder = Callable[[list[str]], np.ndarray]


def embed(textes: list[str]) -> np.ndarray:
    """Vecteurs normalisés : leur produit scalaire est la similarité cosinus."""
    r = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": MODELE_EMBEDDING, "input": textes},
        timeout=120,
    )
    r.raise_for_status()
    v = np.asarray(r.json()["embeddings"], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def lire_document(chemin: Path) -> tuple[dict[str, str], str]:
    """Sépare l'en-tête du texte. Sans en-tête, un document est interne (choix prudent)."""
    texte = chemin.read_text(encoding="utf-8-sig")
    meta = {"acces": "interne", "source": chemin.name}
    if texte.startswith("---\n"):
        entete, _, texte = texte[4:].partition("\n---\n")
        for ligne in entete.splitlines():
            cle, _, valeur = ligne.partition(":")
            meta[cle.strip()] = valeur.strip()
    if meta["acces"] not in ACCES_VALIDES:
        raise ValueError(f"{chemin.name} : accès inconnu « {meta['acces']} »")
    return meta, texte.strip()


def decouper(texte: str, taille: int = TAILLE_MORCEAU) -> list[str]:
    """Regroupe les paragraphes sans dépasser `taille` ; coupe les paragraphes trop longs."""
    morceaux: list[str] = []
    courant = ""
    for paragraphe in (p.strip() for p in texte.split("\n\n")):
        while len(paragraphe) > taille:
            if courant:
                morceaux.append(courant)
                courant = ""
            coupe = max(paragraphe.rfind(s, 0, taille) for s in ("\n", " "))
            coupe = coupe if coupe > 0 else taille
            morceaux.append(paragraphe[:coupe].strip())
            paragraphe = paragraphe[coupe:].strip()
        if not paragraphe:
            continue
        if courant and len(courant) + 2 + len(paragraphe) > taille:
            morceaux.append(courant)
            courant = paragraphe
        else:
            courant = f"{courant}\n\n{paragraphe}" if courant else paragraphe
    if courant:
        morceaux.append(courant)
    return morceaux


def construire_index(embedder: Embedder = embed) -> int:
    """Indexe corpus/*.md et renvoie le nombre de morceaux."""
    morceaux: list[dict] = []
    for chemin in sorted(CORPUS_DIR.glob("*.md")):
        meta, texte = lire_document(chemin)
        for i, morceau in enumerate(decouper(texte, TAILLE_MORCEAU)):
            morceaux.append({
                "id": f"{chemin.stem}-{i}",
                "fichier": chemin.name,
                "source": meta["source"],
                "acces": meta["acces"],
                "texte": morceau,
            })
    if not morceaux:
        raise ValueError(f"Aucun document dans {CORPUS_DIR}")
    textes = [m["texte"] for m in morceaux]
    vecteurs = np.vstack([
        embedder(textes[i:i + LOT]) for i in range(0, len(textes), LOT)
    ])
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    lignes = [json.dumps(m, ensure_ascii=False) for m in morceaux]
    (INDEX_DIR / "morceaux.jsonl").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    np.save(INDEX_DIR / "vecteurs.npy", vecteurs)
    return len(morceaux)


def charger_index() -> tuple[list[dict], np.ndarray]:
    texte = (INDEX_DIR / "morceaux.jsonl").read_text(encoding="utf-8")
    morceaux = [json.loads(ligne) for ligne in texte.split("\n") if ligne]
    return morceaux, np.load(INDEX_DIR / "vecteurs.npy")


if __name__ == "__main__":
    print(f"{construire_index()} morceaux indexés")
