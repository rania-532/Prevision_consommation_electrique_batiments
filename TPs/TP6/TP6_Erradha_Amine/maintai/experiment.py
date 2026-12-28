"""Compare plusieurs valeurs de C. Usage : python -m maintai.experiment"""
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from maintai.config import get_settings
from maintai.data import load_data, split
from maintai.tracking import log_run
from maintai.train import scores


def main() -> None:
    s = get_settings()
    X_train, X_test, y_train, y_test = split(load_data(s.data_path))
    s.models_dir.mkdir(parents=True, exist_ok=True)
    for c in (0.01, 0.1, 1.0, 10.0):
        model = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=1000))
        model.fit(X_train, y_train)
        result = scores(y_test, model.predict_proba(X_test)[:, 1] >= s.threshold)
        path = s.models_dir / "candidate.joblib"
        joblib.dump(model, path)
        log_run({"C": c, "threshold": s.threshold}, result, s.data_path, path)
        print(f"C={c}: {result}")


if __name__ == "__main__":
    main()
