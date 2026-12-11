"""Interface Streamlit : choisir un bâtiment et un jour, comparer prévu et réel."""

import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.title("Prévision de la consommation électrique")
st.caption("Aide à la décision : prévision horaire du lendemain, produite à 11 h.")

batiments = requests.get(f"{API_URL}/batiments", timeout=10).json()
batiment = st.selectbox("Bâtiment", batiments)
# 2017 = période de test ; les 14 premiers jours manquent de retards
jour = st.date_input(
    "Jour à prévoir",
    pd.Timestamp("2017-06-15"),
    min_value=pd.Timestamp("2017-01-15"),
    max_value=pd.Timestamp("2017-12-31"),
)

if st.button("Prévoir"):
    r = requests.get(
        f"{API_URL}/prevision/{batiment}", params={"jour": jour.isoformat()}, timeout=30
    )
    if r.ok:
        df = pd.DataFrame(r.json()["points"]).set_index("timestamp")
        st.line_chart(df[["prevu_kwh", "reel_kwh"]])
        reel = df.dropna(subset=["reel_kwh"])
        if not reel.empty:
            erreur = (reel["prevu_kwh"] - reel["reel_kwh"]).abs().mean()
            st.metric("MAE du jour (kWh)", f"{erreur:.1f}")
    else:
        st.error(r.json().get("detail", "Erreur de l'API"))