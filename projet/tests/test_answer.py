import pytest

from monprojet.config import QUESTION_MAX
from monprojet.rag import answer
from monprojet.rag.answer import REFUS, chercher, repondre

QUESTION = "Que régule la gestion technique du bâtiment ?"


def fichiers(morceaux):
    return {m["fichier"] for m in morceaux}


def test_lecteur_ne_voit_pas_les_documents_internes(mini_index, faux_embedder):
    r = chercher("code du local technique", "lecteur", index=mini_index, embedder=faux_embedder)
    assert fichiers(r) == {"guide_public.md"}


def test_gestionnaire_voit_les_documents_internes(mini_index, faux_embedder):
    r = chercher(
        "code du local technique", "gestionnaire", index=mini_index, embedder=faux_embedder
    )
    assert r[0]["fichier"] == "procedures_internes.md"


def test_role_inconnu_ne_voit_rien(mini_index, faux_embedder):
    assert chercher(QUESTION, "pirate", index=mini_index, embedder=faux_embedder) == []


def test_refus_sans_appeler_le_modele(mini_index, faux_embedder, monkeypatch):
    monkeypatch.setattr(answer, "SCORE_MIN", 0.99)
    r = repondre(
        QUESTION, "lecteur", index=mini_index, embedder=faux_embedder,
        llm=lambda m: pytest.fail("le modèle ne doit pas être appelé"),
    )
    assert r == {"reponse": REFUS, "sources": [], "refus": True}


def test_reponse_avec_sources(mini_index, faux_embedder, monkeypatch):
    monkeypatch.setattr(answer, "SCORE_MIN", 0.2)
    r = repondre(
        QUESTION, "lecteur", index=mini_index, embedder=faux_embedder,
        llm=lambda m: "Le chauffage [guide_public.md].",
    )
    assert r["refus"] is False
    assert [s["fichier"] for s in r["sources"]] == ["guide_public.md"]


def test_contexte_de_prevision_transmis(mini_index, faux_embedder, monkeypatch):
    monkeypatch.setattr(answer, "SCORE_MIN", 0.2)
    recus = []
    repondre(
        QUESTION, "lecteur", contexte="pic prévu à 14 h", index=mini_index,
        embedder=faux_embedder, llm=lambda m: recus.extend(m) or "ok",
    )
    assert "pic prévu à 14 h" in recus[-1]["content"]


def test_question_trop_longue_refusee(mini_index, faux_embedder):
    with pytest.raises(ValueError):
        repondre("a" * (QUESTION_MAX + 1), "lecteur", index=mini_index, embedder=faux_embedder)
