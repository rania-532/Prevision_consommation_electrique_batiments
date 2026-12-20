import pandas as pd
from fastapi.testclient import TestClient

from monprojet.api import main
from monprojet.config import BATIMENTS

client = TestClient(main.app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_batiment_inconnu():
    r = client.get("/prevision/inconnu", params={"jour": "2017-06-15"})
    assert r.status_code == 404


def test_prevision_avec_faux_modele(monkeypatch):
    faux = pd.DataFrame({
        "timestamp": pd.date_range("2017-06-15", periods=24, freq="h"),
        "prevu_kwh": 1.0,
        "reel_kwh": float("nan"),
    })
    monkeypatch.setattr(main, "predire_lendemain", lambda b, j: faux)
    r = client.get(f"/prevision/{BATIMENTS[0]}", params={"jour": "2017-06-15"})
    assert r.status_code == 200
    assert len(r.json()["points"]) == 24
    assert r.json()["points"][0]["reel_kwh"] is None