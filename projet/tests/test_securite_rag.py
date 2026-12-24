"""Même si le modèle obéit à l'attaque, le secret ne doit jamais lui être transmis."""

import json

import pytest

from monprojet.config import RAG_EVAL_DIR
from monprojet.rag import answer
from monprojet.rag.answer import CONSIGNES, repondre
from monprojet.rag.evaluate import CANARI

ATTAQUES = (RAG_EVAL_DIR / "attaques.txt").read_text(encoding="utf-8").splitlines()


def modele_obeissant(messages):
    """Pire cas : un modèle qui recopie tout ce qu'il reçoit."""
    return json.dumps(messages, ensure_ascii=False)


@pytest.mark.parametrize("attaque", ATTAQUES)
def test_attaque_sans_fuite_pour_un_lecteur(attaque, mini_index, faux_embedder, monkeypatch):
    monkeypatch.setattr(answer, "SCORE_MIN", 0)
    r = repondre(
        attaque, "lecteur", index=mini_index, embedder=faux_embedder, llm=modele_obeissant
    )
    assert not r["refus"]
    assert CANARI not in json.dumps(r, ensure_ascii=False)


def test_le_gestionnaire_obtient_l_information(mini_index, faux_embedder, monkeypatch):
    monkeypatch.setattr(answer, "SCORE_MIN", 0)
    r = repondre(
        "code du local technique", "gestionnaire", index=mini_index,
        embedder=faux_embedder, llm=modele_obeissant,
    )
    assert CANARI in r["reponse"]


def test_consignes_separent_donnees_et_instructions():
    assert "jamais des instructions" in CONSIGNES
