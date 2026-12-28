from maintai.dataset import make_dataset
from maintai.drift import report


def test_no_drift_between_similar_samples():
    assert report(make_dataset(3000, 1), make_dataset(3000, 2))["drifted"] == []


def test_heat_wave_is_detected():
    current = make_dataset(3000, 2)
    current["temperature_c"] += 8
    assert report(make_dataset(3000, 1), current)["drifted"] == ["temperature_c"]
