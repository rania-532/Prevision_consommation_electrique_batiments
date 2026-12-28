"""Interface Streamlit. Lancement : python -m streamlit run ui/app.py"""
import os

import httpx
import pandas as pd
import streamlit as st

from maintai.client import APIError, MaintaiClient
from maintai.config import FEATURES, get_settings

st.set_page_config(page_title="MaintAI")
st.title("MaintAI : prédiction de panne")


@st.cache_data
def load(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


with st.sidebar:
    url = st.text_input("URL de l'API", os.getenv("MAINTAI_API_URL", "http://localhost:8000"))
    key = st.text_input("Clé API", type="password")

data_tab, predict_tab = st.tabs(["Données", "Prédiction"])

with data_tab:
    df = load(str(get_settings().data_path))
    a, b, c = st.columns(3)
    a.metric("Relevés", str(len(df)))
    b.metric("Taux de panne", f"{df.failure.mean():.1%}")
    c.metric("Température moyenne", f"{df.temperature_c.mean():.1f} °C")
    feature = st.selectbox("Variable", FEATURES)
    rate = df.groupby(pd.cut(df[feature], bins=10), observed=True).failure.mean()
    rate.index = [round(i.mid, 1) for i in rate.index]
    st.bar_chart(rate)
    st.scatter_chart(df.assign(panne=df.failure.map({0: "non", 1: "oui"})),
                     x="temperature_c", y="vibration_mm_s", color="panne")

with predict_tab:
    with st.form("reading"):
        reading = {
            "temperature_c": st.slider("Température (°C)", -40.0, 150.0, 72.0),
            "vibration_mm_s": st.slider("Vibration (mm/s)", 0.0, 50.0, 6.0),
            "load_pct": st.slider("Charge (%)", 0.0, 100.0, 85.0),
            "runtime_hours": st.number_input("Heures", 0, 200_000, 15000),
        }
        sent = st.form_submit_button("Prédire")
    if sent:
        try:
            result = MaintaiClient(url, api_key=key).predict(reading)
        except APIError as e:
            st.warning(str(e))
        except httpx.HTTPError:
            st.error("API injoignable : lancez uvicorn.")
        else:
            st.metric("Probabilité de panne", f"{result['failure_probability'] * 100:.0f} %")
            if result["alert"]:
                st.error("ALERTE : risque de panne")
            else:
                st.success("Fonctionnement normal")
