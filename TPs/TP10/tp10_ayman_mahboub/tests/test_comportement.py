"""TP10 · sprint 3 : le comportement attendu du modèle, vérifié après chaque entraînement."""
import joblib
import pandas as pd
import pytest

from maintai.config import FEATURES, get_settings
from maintai.data import load_data, split
from maintai.evaluation import balayer, matrice_confusion, metriques

SAINE = {"temperature_c": 55.0, "vibration_mm_s": 1.5, "load_pct": 45.0, "runtime_hours": 4000}
USEE = {"temperature_c": 82.0, "vibration_mm_s": 8.5, "load_pct": 92.0, "runtime_hours": 18000}
MOYENNE = {"temperature_c": 60.0, "vibration_mm_s": 3.0, "load_pct": 60.0, "runtime_hours": 10000}
PLAGES = {
    "temperature_c": [40, 55, 70, 85],
    "vibration_mm_s": [0.5, 3, 6, 10],
    "load_pct": [20, 45, 70, 100],
    "runtime_hours": [0, 6000, 12000, 20000],
}


@pytest.fixture
def model(trained_model):
    return joblib.load(trained_model / "models" / "model.joblib")


@pytest.fixture
def mesures(model, trained_model):
    _, X_test, _, y_test = split(load_data(trained_model / "sensors.csv"))
    return y_test, model.predict_proba(X_test)[:, 1]


def risque(model, releve: dict) -> float:
    return float(model.predict_proba(pd.DataFrame([releve])[FEATURES])[0, 1])


# Qualité minimale
def test_le_modele_rate_peu_de_pannes_sans_noyer_l_atelier(mesures):
    m = metriques(matrice_confusion(*mesures, get_settings().threshold))
    assert m["rappel"] >= 0.80
    assert m["precision"] >= 0.40


def test_le_seuil_choisi_coute_moins_cher_que_l_ancien(mesures):
    choisi, ancien = balayer(*mesures, 10000, 1500, seuils=[get_settings().threshold, 0.3])
    assert choisi["cout"] < ancien["cout"]


# Direction
@pytest.mark.parametrize("variable", FEATURES)
def test_le_risque_monte_avec_chaque_variable(model, variable):
    risques = [risque(model, {**MOYENNE, variable: v}) for v in PLAGES[variable]]
    assert risques == sorted(risques) and risques[0] < risques[-1]


# Invariance
def test_l_ordre_des_champs_ne_compte_pas(model):
    melange = {nom: MOYENNE[nom] for nom in reversed(FEATURES)}
    assert risque(model, melange) == risque(model, MOYENNE)


# Cas évidents
def test_une_machine_saine_ne_sonne_pas_et_une_machine_usee_sonne(model):
    seuil = get_settings().threshold
    assert risque(model, SAINE) < seuil <= risque(model, USEE)
