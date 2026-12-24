
"""Interface Streamlit : prévision J+1 d'un bâtiment, comparée au réel, pour aider à décider."""

import os
from datetime import date, timedelta

import altair as alt
import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

# 2017 = période de test : le modèle final n'a vu que 2016
PREMIER_JOUR, DERNIER_JOUR = date(2017, 1, 1), date(2017, 12, 31)
A_DERIVE = {"Fox_assembly_Lakeisha", "Fox_office_Berniece", "Fox_education_Kendrick"}

USAGES = {
    "assembly": "Salle ouverte au public",
    "education": "Enseignement",
    "lodging": "Hébergement",
    "office": "Bureaux",
    "public": "Services publics",
}

BLEU, ORANGE, ROUGE = "#2a6f97", "#e08e45", "#b5342c"

st.set_page_config(page_title="Prévision électrique", layout="wide")

# Personnalisation de la présentation
st.markdown("""
<style>
    /* Réduire l'espace vide en haut de la page */
    .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
    }

    /* Espacement sous le titre principal */
    h1 {
        margin-bottom: 0.5rem;
    }

    /* Espacement sous le nom du bâtiment */
    h2 {
        margin-bottom: 2rem;
    }

    /* Espacement avant les onglets */
    div[data-testid="stTabs"] {
        margin-top: 1.5rem;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=600, show_spinner=False)
def lister_batiments(api_url: str, cle: str) -> list[str]:
    r = requests.get(
        f"{api_url}/batiments",
        headers={"X-API-Key": cle},
        timeout=10
    )
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=600, show_spinner=False)
def charger_jour(api_url: str, cle: str, batiment: str, jour: str) -> pd.DataFrame:
    r = requests.get(
        f"{api_url}/prevision/{batiment}",
        params={"jour": jour},
        headers={"X-API-Key": cle},
        timeout=30
    )
    if not r.ok:
        raise ValueError(r.json().get("detail", "Erreur de l'API"))

    df = pd.DataFrame(r.json()["points"])
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["reel_kwh"] = pd.to_numeric(df["reel_kwh"], errors="coerce")
    return df


def demander(api_url: str, cle: str, corps: dict) -> dict:
    r = requests.post(
        f"{api_url}/assistant",
        json=corps,
        headers={"X-API-Key": cle},
        timeout=200
    )
    if not r.ok:
        raise ValueError(r.json().get("detail", "Erreur de l'API"))
    return r.json()


def nom_affiche(batiment: str) -> str:
    _, type_, nom = batiment.split("_", 2)
    return f"{nom} ({USAGES.get(type_, type_)})"


def courbe(df: pd.DataFrame, seuil: float) -> alt.Chart:
    long = df.melt(
        "timestamp",
        ["prevu_kwh", "reel_kwh"],
        var_name="serie",
        value_name="kwh"
    ).dropna()

    long["serie"] = long["serie"].map({
        "prevu_kwh": "Prévu",
        "reel_kwh": "Réel"
    })

    lignes = alt.Chart(long).mark_line(strokeWidth=2).encode(
        x=alt.X("timestamp:T", title=None),
        y=alt.Y("kwh:Q", title="kWh par heure"),
        color=alt.Color(
            "serie:N",
            title=None,
            scale=alt.Scale(
                domain=["Prévu", "Réel"],
                range=[BLEU, ORANGE]
            )
        ),
        tooltip=[
            alt.Tooltip("timestamp:T", title="Heure", format="%d/%m %Hh"),
            alt.Tooltip("serie:N", title="Série"),
            alt.Tooltip("kwh:Q", title="kWh", format=".1f")
        ],
    )

    regle = alt.Chart(
        pd.DataFrame({"y": [seuil]})
    ).mark_rule(
        color=ROUGE,
        strokeDash=[6, 4]
    ).encode(y="y:Q")

    return (lignes + regle).properties(height=360).interactive()


def barres_ecart(reel: pd.DataFrame) -> alt.Chart:
    return alt.Chart(reel).mark_bar().encode(
        x=alt.X("timestamp:T", title=None),
        y=alt.Y("ecart:Q", title="Prévu − réel (kWh)"),
        color=alt.condition(
            alt.datum.ecart > 0,
            alt.value(ORANGE),
            alt.value(BLEU)
        ),
        tooltip=[
            alt.Tooltip("timestamp:T", title="Heure", format="%d/%m %Hh"),
            alt.Tooltip("ecart:Q", title="Écart (kWh)", format="+.1f")
        ],
    ).properties(height=300)


def carte_chaleur(df: pd.DataFrame) -> alt.Chart:
    d = df.assign(
        jour=df["timestamp"].dt.strftime("%d/%m"),
        heure=df["timestamp"].dt.hour
    )

    return alt.Chart(d).mark_rect().encode(
        x=alt.X("heure:O", title="Heure de la journée"),
        y=alt.Y(
            "jour:O",
            title=None,
            sort=list(dict.fromkeys(d["jour"]))
        ),
        color=alt.Color(
            "prevu_kwh:Q",
            title="kWh prévus",
            scale=alt.Scale(scheme="orangered")
        ),
        tooltip=[
            alt.Tooltip("jour:O", title="Jour"),
            alt.Tooltip("heure:O", title="Heure"),
            alt.Tooltip("prevu_kwh:Q", title="kWh prévus", format=".1f")
        ],
    ).properties(height=40 * d["jour"].nunique() + 60)


# En-tête
st.title(" Prévision de la consommation électrique")

st.caption(
    "Aide à la décision : prévision horaire du lendemain, produite à 11 h."
)

with st.sidebar:
    cle = st.text_input(
        "Clé d'accès",
        value=os.getenv("API_KEY", ""),
        type="password"
    ).strip()

if not cle:
    st.info("Saisissez votre clé d'accès dans la barre latérale.")
    st.stop()

if not cle.isascii():
    st.error("Clé d'accès refusée : vérifiez la saisie.")
    st.stop()

try:
    batiments = lister_batiments(API_URL, cle)
except requests.HTTPError as erreur:
    if erreur.response is not None and erreur.response.status_code == 401:
        st.error("Clé d'accès refusée : vérifiez la saisie.")
    else:
        st.error(f"Erreur de l'API : {erreur}")
    st.stop()
except requests.RequestException:
    st.error(
        f"L'API ne répond pas ({API_URL}). Lancez-la avec : "
        "uvicorn monprojet.api.main:app"
    )
    st.stop()


# Paramètres latéraux
with st.sidebar:
    st.header("Paramètres")

    batiment = st.selectbox(
        "Bâtiment",
        batiments,
        format_func=nom_affiche
    )

    mode = st.radio(
        "Période",
        ["Une journée", "Une semaine"],
        horizontal=True
    )

    jour = st.date_input(
        "Premier jour à prévoir",
        date(2017, 6, 15),
        min_value=PREMIER_JOUR,
        max_value=DERNIER_JOUR
    )

    percentile = st.slider(
        "Seuil de consommation élevée (percentile)",
        50,
        99,
        90,
        help="Les heures prévues au-dessus de ce seuil sont signalées."
    )


# Préparation des dates
nb_jours = 1 if mode == "Une journée" else min(
    7,
    (DERNIER_JOUR - jour).days + 1
)

jours = [
    (jour + timedelta(days=i)).isoformat()
    for i in range(nb_jours)
]


# Récupération des prévisions
try:
    with st.spinner("Calcul de la prévision..."):
        df = pd.concat(
            [charger_jour(API_URL, cle, batiment, j) for j in jours],
            ignore_index=True
        )

except (requests.RequestException, ValueError) as erreur:
    st.error(f"Prévision impossible : {erreur}")
    st.stop()


# Calcul des indicateurs
df["ecart"] = df["prevu_kwh"] - df["reel_kwh"]

reel = df.dropna(subset=["reel_kwh"])

seuil = df["prevu_kwh"].quantile(percentile / 100)

hautes = df[df["prevu_kwh"] > seuil]

pic = df.loc[df["prevu_kwh"].idxmax()]


# Nom du bâtiment
st.subheader(nom_affiche(batiment))

if batiment in A_DERIVE:
    st.warning(
        "Ce bâtiment consomme 26 à 33 % de plus en 2017 qu'en 2016 : "
        "la prévision y est moins fiable (ADR 005)."
    )

# Espacement entre le bâtiment et les indicateurs
st.markdown(
    "<div style='height: 20px;'></div>",
    unsafe_allow_html=True
)


# Cartes des indicateurs
c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Énergie prévue",
    f"{df['prevu_kwh'].sum():,.0f} kWh".replace(",", " ")
)

c2.metric(
    "Pic prévu",
    f"{pic['prevu_kwh']:.0f} kWh",
    f"à {pic['timestamp']:%Hh le %d/%m}",
    delta_color="off"
)

c3.metric(
    "Heures au-dessus du seuil",
    f"{len(hautes)} h",
    f"seuil {seuil:.0f} kWh",
    delta_color="off"
)

if reel.empty:
    c4.metric(
        "Erreur moyenne (MAE)",
        "—",
        "pas de mesure réelle",
        delta_color="off"
    )
else:
    mae = reel["ecart"].abs().mean()

    c4.metric(
        "Erreur moyenne (MAE)",
        f"{mae:.1f} kWh",
        f"{100 * mae / reel['reel_kwh'].mean():.1f} % de la consommation moyenne",
        delta_color="off"
    )


# Espacement entre les cartes et les onglets
st.markdown(
    "<div style='height: 35px;'></div>",
    unsafe_allow_html=True
)


# Navigation par onglets
onglets = ["Prévision", "Écarts prévu / réel", "Données", "Assistant"]

if nb_jours > 1:
    onglets.insert(2, "Profil horaire")

tabs = dict(zip(onglets, st.tabs(onglets)))


# Onglet Prévision
with tabs["Prévision"]:
    st.altair_chart(courbe(df, seuil), use_container_width=True)

    st.caption(
        "Ligne pointillée rouge : seuil de consommation élevée."
    )

    with st.expander(f"Heures à surveiller ({len(hautes)})"):
        st.dataframe(
            hautes[["timestamp", "prevu_kwh"]].rename(
                columns={
                    "timestamp": "Heure",
                    "prevu_kwh": "kWh prévus"
                }
            ),
            hide_index=True
        )


# Onglet Écarts prévu / réel
with tabs["Écarts prévu / réel"]:
    if reel.empty:
        st.info(
            "Aucune consommation réelle disponible sur cette période."
        )
    else:
        st.altair_chart(
            barres_ecart(reel),
            use_container_width=True
        )

        st.caption(
            "Orange : prévision trop haute. Bleu : prévision trop basse."
        )


# Onglet Profil horaire
if "Profil horaire" in tabs:
    with tabs["Profil horaire"]:
        st.altair_chart(
            carte_chaleur(df),
            use_container_width=True
        )

        st.caption(
            "Plus c'est foncé, plus la consommation prévue est élevée."
        )


# Onglet Données
with tabs["Données"]:
    st.dataframe(
        df[["timestamp", "prevu_kwh", "reel_kwh", "ecart"]].round(1),
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Télécharger en CSV",
        df.to_csv(index=False).encode("utf-8"),
        file_name=f"prevision_{batiment}_{jours[0]}.csv",
        mime="text/csv"
    )


# Onglet Assistant
with tabs["Assistant"]:
    st.caption(
        "Réponses tirées des documents du projet. Vérifiez la source avant de décider."
    )

    question = st.text_area("Votre question", max_chars=500)

    avec_prevision = st.checkbox(
        "Utiliser la prévision du jour choisi comme contexte"
    )

    envoyer = st.button("Demander")
    if envoyer and len(question.strip()) < 3:
        st.warning("Écrivez une question d'au moins 3 caractères.")
    elif envoyer:
        corps = {"question": question.strip()}
        if avec_prevision:
            corps |= {"batiment": batiment, "jour": jours[0]}

        try:
            with st.spinner("Recherche dans les documents..."):
                resultat = demander(API_URL, cle, corps)
        except (requests.RequestException, ValueError) as erreur:
            st.error(f"Réponse impossible : {erreur}")
        else:
            if resultat["refus"]:
                st.warning(resultat["reponse"])
            else:
                st.write(resultat["reponse"])
                for s in resultat["sources"]:
                    st.caption(f"Source : {s['source']} ({s['fichier']})")


# Limites du modèle
with st.expander("Limites à connaître"):
    st.markdown(
        "- Démonstration sur des jours de 2017 : ce n'est pas une prévision en temps réel.\n"
        "- Le modèle n'utilise pas la météo (ADR 005).\n"
        "- Un seul site (Fox) : la généralisation à d'autres climats n'est pas testée.\n"
        "- Trois bâtiments ont changé de niveau entre 2016 et 2017 et sont moins bien prévus."
    )
