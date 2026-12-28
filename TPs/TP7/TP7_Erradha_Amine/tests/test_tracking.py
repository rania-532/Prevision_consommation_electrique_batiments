from maintai.tracking import data_hash


def test_data_hash_changes_with_content(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text("a")
    first = data_hash(f)
    f.write_text("b")
    assert data_hash(f) != first
