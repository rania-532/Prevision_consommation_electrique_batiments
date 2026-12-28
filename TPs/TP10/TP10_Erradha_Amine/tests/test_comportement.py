import joblib
import numpy as np
import pytest

from maintai.config import FEATURES, get_settings
from maintai.explain import explain

BASE = {"temperature_c": 65.0, "vibration_mm_s": 4.0, "load_pct": 70.0, "runtime_hours": 9000}


@pytest.fixture
def model(trained_model):
    return joblib.load(get_settings().model_path)


def proba(model, reading):
    import pandas as pd
    return model.predict_proba(pd.DataFrame([reading], columns=FEATURES))[0, 1]


@pytest.mark.parametrize("feature", FEATURES)
def test_risk_increases_with_each_feature(model, feature):
    assert proba(model, {**BASE, feature: BASE[feature] * 1.3}) > proba(model, BASE)


def test_base_plus_contributions_is_the_logit(model):
    result = explain(model, BASE, FEATURES)
    p = proba(model, BASE)
    total = result["base"] + sum(result["contributions"].values())
    assert total == pytest.approx(np.log(p / (1 - p)))
