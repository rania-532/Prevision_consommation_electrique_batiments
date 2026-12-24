import pandas as pd
import pytest
import requests
import streamlit as st
from streamlit.testing.v1 import AppTest

from monprojet.config import ROOT_DIR

APP = str(ROOT_DIR / "ui" / "app.py")


class FausseReponse:
    ok = True
    status_code = 200

    def __init__(self, corps):
        self.corps = corps

    def json(self):
        return self.corps

    def raise_for_status(self):
        pass


@pytest.fixture
def api(monkeypatch):
    """Fausse API ; renvoie la liste des corps envoyés à l'assistant."""
    st.cache_data.clear()
    monkeypatch.delenv("API_KEY", raising=False)
    envois = []
    heures = pd.date_range("2017-06-15", periods=24, freq="h")
    points = [
        {"timestamp": h.isoformat(), "prevu_kwh": float(h.hour), "reel_kwh": 1.0}
        for h in heures
    ]

    def get(url, headers=None, **kwargs):
        assert headers == {"X-API-Key": "k-lecteur"}
        return FausseReponse(
            ["Fox_office_Test"] if url.endswith("/batiments") else {"points": points}
        )

    def post(url, json=None, headers=None, **kwargs):
        assert headers == {"X-API-Key": "k-lecteur"}
        envois.append(json)
        return FausseReponse({
            "reponse": "La GTB régule le chauffage.",
            "sources": [{"fichier": "guide.md", "source": "Guide", "score": 0.8}],
            "refus": False,
        })

    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(requests, "post", post)
    return envois


def test_demande_une_cle(api):
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    assert "clé d'accès" in app.info[0].value
    assert not app.selectbox


def test_assistant_affiche_reponse_et_sources(api):
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.text_input[0].set_value("k-lecteur").run()
    assert not app.exception
    app.text_area[0].set_value("À quoi sert une GTB ?")
    app.checkbox[0].check().run()
    next(b for b in app.button if b.label == "Demander").click().run()
    assert not app.exception
    assert api == [{
        "question": "À quoi sert une GTB ?",
        "batiment": "Fox_office_Test",
        "jour": "2017-06-15",
    }]
    assert any("régule le chauffage" in m.value for m in app.markdown)
    assert any("Guide (guide.md)" in c.value for c in app.caption)
