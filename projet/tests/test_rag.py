import pytest

from monprojet.rag import index as rag_index
from monprojet.rag.index import charger_index, construire_index, decouper, lire_document


def test_decouper_respecte_la_taille():
    texte = "\n\n".join(f"Paragraphe {i} " + "mot " * 20 for i in range(10))
    morceaux = decouper(texte, taille=300)
    assert len(morceaux) > 1
    assert all(len(m) <= 300 for m in morceaux)


def test_paragraphe_trop_long_est_coupe_sans_perte():
    texte = "mot " * 200
    morceaux = decouper(texte, taille=100)
    assert all(len(m) <= 100 for m in morceaux)
    assert " ".join(morceaux).split() == texte.split()


def test_entete_lu(tmp_path):
    f = tmp_path / "doc.md"
    f.write_text("---\nacces: public\nsource: Mon guide\n---\nBonjour", encoding="utf-8")
    assert lire_document(f) == ({"acces": "public", "source": "Mon guide"}, "Bonjour")


def test_sans_entete_le_document_est_interne(tmp_path):
    f = tmp_path / "doc.md"
    f.write_text("Bonjour", encoding="utf-8")
    assert lire_document(f)[0] == {"acces": "interne", "source": "doc.md"}


def test_acces_inconnu_refuse(tmp_path):
    f = tmp_path / "doc.md"
    f.write_text("---\nacces: secret\n---\nBonjour", encoding="utf-8")
    with pytest.raises(ValueError):
        lire_document(f)


def test_construire_et_charger(tmp_path, monkeypatch, faux_embedder):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.md").write_text("---\nacces: public\n---\nChauffage", encoding="utf-8")
    (corpus / "b.md").write_text("Procédure", encoding="utf-8")
    monkeypatch.setattr(rag_index, "CORPUS_DIR", corpus)
    monkeypatch.setattr(rag_index, "INDEX_DIR", tmp_path / "index")
    assert construire_index(faux_embedder) == 2
    morceaux, vecteurs = charger_index()
    assert [m["acces"] for m in morceaux] == ["public", "interne"]
    assert vecteurs.shape == (2, 256)
