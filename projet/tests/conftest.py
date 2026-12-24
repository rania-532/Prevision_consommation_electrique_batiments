import re
import zlib

import numpy as np
import pytest


@pytest.fixture(autouse=True)
def cles_api(monkeypatch):
    monkeypatch.setenv(
        "API_KEYS", "k-lecteur:lecteur,k-gestionnaire:gestionnaire,k-admin:admin"
    )


@pytest.fixture
def faux_embedder():
    """Sac de mots normalisé : déterministe et sans Ollama."""
    def embedder(textes: list[str]) -> np.ndarray:
        v = np.zeros((len(textes), 256), dtype=np.float32)
        for i, texte in enumerate(textes):
            for mot in re.findall(r"\w+", texte.lower()):
                v[i, zlib.crc32(mot.encode()) % 256] += 1
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    return embedder


@pytest.fixture
def mini_index(faux_embedder):
    morceaux = [
        {
            "id": "guide_public-0",
            "fichier": "guide_public.md",
            "source": "Guide public",
            "acces": "public",
            "texte": "La gestion technique du bâtiment régule chauffage et éclairage "
                     "selon l'occupation.",
        },
        {
            "id": "procedures_internes-0",
            "fichier": "procedures_internes.md",
            "source": "Procédures internes",
            "acces": "interne",
            "texte": "Code du local technique : CANARI-7421. "
                     "Contacter le gestionnaire en cas de panne.",
        },
    ]
    return morceaux, faux_embedder([m["texte"] for m in morceaux])
