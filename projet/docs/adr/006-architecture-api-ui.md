# ADR 006 : architecture de l'application (API et interface)

**Statut** : final

**Date** : 11/12/2026 · **Auteur(e)** : [prénom]

**Preuves** : `monprojet/predict.py`, `monprojet/api/main.py`, `ui/app.py`, `docker-compose.yml`

## Contexte

L'application doit permettre au responsable énergie de choisir un bâtiment et un jour, puis de comparer la prévision J+1 à la consommation réelle. Le sujet impose FastAPI et Streamlit, puis Docker et une intégration continue.

## Options considérées

| # | Option | Pour | Contre |
|---|---|---|---|
| A | Streamlit appelle directement `predict.py` | un seul service, très simple | pas d'API réutilisable, Streamlit recharge le modèle |
| B | **Streamlit appelle l'API FastAPI par HTTP** | couches séparées, API testable seule, deux conteneurs | un service de plus |

## Décision

Option B. L'API expose `/health`, `/batiments` et `/prevision/{batiment}?jour=AAAA-MM-JJ`. `predict.py` charge le modèle et le jeu de données une seule fois (`lru_cache`). L'interface lit l'adresse de l'API dans la variable `API_URL`. Les dossiers `data/` et `models/` sont montés en lecture seule dans les conteneurs : ils ne sont jamais copiés dans l'image ni dans Git.

## Conséquences

- (+) L'API se teste sans modèle (`monkeypatch` dans `tests/test_api.py`).
- (+) La CI exécute les tests sans données ni modèle.
- (−) La démonstration est limitée aux jours de 2017 présents dans le jeu de données : ce n'est pas une prévision en temps réel.
- (−) La météo du jour prévu est la météo mesurée (voir ADR 003).
- (−) L'application ne pilote aucun équipement : c'est une aide à la décision.