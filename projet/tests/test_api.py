import pandas as pd
import pytest
import requests
from fastapi.testclient import TestClient

from monprojet.api import main
from monprojet.config import BATIMENTS, QUESTION_MAX

client = TestClient(main.app)
LECTEUR = {"X-API-Key": "k-lecteur"}
GESTIONNAIRE = {"X-API-Key": "k-gestionnaire"}
ADMIN = {"X-API-Key": "k-admin"}
REPONSE = {"reponse": "ok", "sources": [], "refus": False}


@pytest.fixture
def faux_modele(monkeypatch):
    faux = pd.DataFrame({
        "timestamp": pd.date_range("2017-06-15", periods=24, freq="h"),
        "prevu_kwh": [float(h) for h in range(24)],
        "reel_kwh": float("nan"),
    })
    monkeypatch.setattr(main, "predire_lendemain", lambda b, j: faux)


@pytest.fixture
def faux_assistant(monkeypatch):
    appels = []

    def repondre(question, role, contexte=None):
        appels.append({"question": question, "role": role, "contexte": contexte})
        return REPONSE

    monkeypatch.setattr(main, "repondre", repondre)
    return appels


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("entetes", [{}, {"X-API-Key": "fausse"}, {"X-API-Key": ""}])
def test_cle_absente_ou_fausse(entetes):
    assert client.get("/batiments", headers=entetes).status_code == 401


def test_batiments_avec_cle():
    r = client.get("/batiments", headers=LECTEUR)
    assert r.status_code == 200
    assert r.json() == BATIMENTS


def test_sans_api_keys_tout_est_refuse(monkeypatch):
    monkeypatch.delenv("API_KEYS")
    assert client.get("/batiments", headers=LECTEUR).status_code == 401
    assert client.get("/batiments", headers={"X-API-Key": ""}).status_code == 401


def test_batiment_inconnu():
    r = client.get("/prevision/inconnu", params={"jour": "2017-06-15"}, headers=LECTEUR)
    assert r.status_code == 404


def test_prevision_sans_cle(faux_modele):
    r = client.get(f"/prevision/{BATIMENTS[0]}", params={"jour": "2017-06-15"})
    assert r.status_code == 401


def test_prevision_avec_faux_modele(faux_modele):
    r = client.get(
        f"/prevision/{BATIMENTS[0]}", params={"jour": "2017-06-15"}, headers=LECTEUR
    )
    assert r.status_code == 200
    assert len(r.json()["points"]) == 24
    assert r.json()["points"][0]["reel_kwh"] is None


def test_prevision_sans_modele(monkeypatch):
    def echec(*args):
        raise FileNotFoundError
    monkeypatch.setattr(main, "predire_lendemain", echec)
    r = client.get(
        f"/prevision/{BATIMENTS[0]}", params={"jour": "2017-06-15"}, headers=LECTEUR
    )
    assert r.status_code == 503


def test_assistant_transmet_le_role(faux_assistant):
    r = client.post("/assistant", json={"question": "Une GTB ?"}, headers=GESTIONNAIRE)
    assert r.json() == REPONSE
    assert faux_assistant == [
        {"question": "Une GTB ?", "role": "gestionnaire", "contexte": None}
    ]


def test_assistant_ajoute_la_prevision(faux_assistant, faux_modele):
    corps = {"question": "Quand est le pic ?", "batiment": BATIMENTS[0], "jour": "2017-06-15"}
    assert client.post("/assistant", json=corps, headers=LECTEUR).status_code == 200
    assert "pic prévu à 23 h" in faux_assistant[0]["contexte"]


def test_assistant_batiment_sans_jour(faux_assistant):
    corps = {"question": "Quand est le pic ?", "batiment": BATIMENTS[0]}
    assert client.post("/assistant", json=corps, headers=LECTEUR).status_code == 422


def test_assistant_question_trop_longue(faux_assistant):
    corps = {"question": "a" * (QUESTION_MAX + 1)}
    assert client.post("/assistant", json=corps, headers=LECTEUR).status_code == 422


def test_assistant_sans_cle(faux_assistant):
    assert client.post("/assistant", json={"question": "Une GTB ?"}).status_code == 401
    assert faux_assistant == []


@pytest.mark.parametrize("erreur", [requests.ConnectionError(), FileNotFoundError()])
def test_assistant_indisponible(monkeypatch, erreur):
    def echec(*args, **kwargs):
        raise erreur
    monkeypatch.setattr(main, "repondre", echec)
    r = client.post("/assistant", json={"question": "Une GTB ?"}, headers=LECTEUR)
    assert r.status_code == 503


def test_reindexer_reserve_a_l_admin(monkeypatch):
    monkeypatch.setattr(main, "construire_index", lambda: 42)
    for entetes in (LECTEUR, GESTIONNAIRE):
        assert client.post("/assistant/reindexer", headers=entetes).status_code == 403
    r = client.post("/assistant/reindexer", headers=ADMIN)
    assert r.status_code == 200
    assert r.json() == {"morceaux": 42}
