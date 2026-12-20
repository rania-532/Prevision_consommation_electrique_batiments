import numpy as np
import pandas as pd
import pytest
 
from monprojet.train import baseline_semaine, baseline_veille, evaluer
 
 
def test_mae_calculee_a_la_main():
    y = pd.Series([10.0, 20.0, 30.0])
    res = evaluer(y, {"m": pd.Series([12.0, 18.0, 33.0])})
    assert res.loc["m", "MAE_kwh"] == pytest.approx(2.33)
 
 
def test_evaluer_refuse_les_nan():
    with pytest.raises(ValueError):
        evaluer(pd.Series([1.0, 2.0]), {"m": pd.Series([1.0, np.nan])})
 
 
def test_baseline_veille_se_replie_sur_avant_veille():
    df = pd.DataFrame({"lag_24": [5.0, np.nan], "lag_48": [1.0, 2.0]})
    assert baseline_veille(df).tolist() == [5.0, 2.0]
 
 
def test_baseline_semaine_est_lag_168():
    df = pd.DataFrame({"lag_168": [7.0, 8.0]})
    assert baseline_semaine(df).tolist() == [7.0, 8.0]
