import json

from maintai.cli import main


def test_cli_predicts(trained_model, tmp_path, capsys):
    path = tmp_path / "r.json"
    path.write_text(json.dumps({"temperature_c": 85, "vibration_mm_s": 9,
                                "load_pct": 95, "runtime_hours": 19000}))
    capsys.readouterr()
    assert main([str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["alert"] is True


def test_cli_rejects_bad_file(settings_env, tmp_path):
    assert main([str(tmp_path / "absent.json")]) == 1
