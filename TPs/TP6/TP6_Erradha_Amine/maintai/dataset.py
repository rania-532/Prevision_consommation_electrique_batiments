"""Données synthétiques de capteurs. Usage : python -m maintai.dataset"""
import numpy as np
import pandas as pd

from maintai.config import SEED, get_settings


def make_dataset(n: int = 5000, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    temp = rng.normal(60, 10, n).round(1)
    vib = rng.gamma(2.0, 1.5, n).round(2)
    load = rng.uniform(20, 100, n).round(1)
    hours = rng.uniform(0, 20000, n).round(0)
    # Le risque augmente avec la chaleur, les vibrations, la charge et l'âge
    risk = (0.08 * (temp - 60) + 0.6 * (vib - 3) + 0.03 * (load - 60)
            + 0.00008 * (hours - 10000) + rng.normal(0, 1, n))
    return pd.DataFrame({"temperature_c": temp, "vibration_mm_s": vib, "load_pct": load,
                         "runtime_hours": hours, "failure": (risk > 2.2).astype(int)})


def main() -> None:
    path = get_settings().data_path
    path.parent.mkdir(parents=True, exist_ok=True)
    df = make_dataset()
    df.to_csv(path, index=False)
    print(f"{len(df)} relevés écrits dans {path} (pannes : {df.failure.mean():.1%})")


if __name__ == "__main__":
    main()
