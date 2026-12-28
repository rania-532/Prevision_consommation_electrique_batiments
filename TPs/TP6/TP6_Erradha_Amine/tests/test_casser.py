import pytest

HEADERS = {"X-API-Key": "test-key"}
OK = {"temperature_c": 60, "vibration_mm_s": 2, "load_pct": 50, "runtime_hours": 5000}


@pytest.mark.parametrize("path,body,code", [
    ("/v1/predict", {k: v for k, v in OK.items() if k != "load_pct"}, 422),
    ("/v1/predict", {**OK, "temperature_c": 500}, 422),
    ("/v1/predict", {**OK, "temperature_c": "chaud"}, 422),
    ("/v1/predict", {**OK, "unknown": 1}, 422),
    ("/v1/inconnue", OK, 404),
])
def test_bad_requests(client, path, body, code):
    assert client.post(path, json=body, headers=HEADERS).status_code == code
