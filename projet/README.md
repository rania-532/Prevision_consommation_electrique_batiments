
# Prévision de la consommation électrique de bâtiments

Application de prévision horaire de la consommation électrique du lendemain, avec API REST et interface web.

Projet du cours **Développement et déploiement d'applications intelligentes** 

**Groupe :** 2

## Objectif

Chaque jour à 11 h, prévoir la consommation électrique des 24 heures du lendemain, pour aider le responsable énergie dans ses décisions. L'application ne pilote aucun équipement.

## Architecture

```text
Interface Streamlit  ──HTTP──>  API FastAPI  ──>  Modèle LightGBM + données préparées
     (port 8501)                (port 8000)
```

## Données

*Building Data Genome Project 2* (BDG2), site Fox, licence CC BY-SA 4.0.

> Miller C. et al., « The Building Data Genome Project 2 », *Scientific Data* 7, 368 (2020).

Les données ne sont pas versionnées. Le fichier `bdg2_elec_clean.parquet` doit être placé dans `data/processed/`.

## Installation

Prérequis : Python 3.11 et Git. Toutes les commandes s'exécutent depuis le dossier `projet/`.

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1      # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
```

## Utilisation

### 1. Entraîner le modèle

```powershell
python -m monprojet.train           # comparaison sur la validation
python -m monprojet.train --test    # évaluation finale sur 2017 et sauvegarde du modèle
```

L'évaluation finale ne doit être lancée qu'une seule fois.

### 2. Lancer l'application

Dans deux terminaux séparés :

```powershell
uvicorn monprojet.api.main:app --reload    # http://localhost:8000/docs
streamlit run ui/app.py                    # http://localhost:8501
```

### Avec Docker

```powershell
docker compose up --build
```

Les dossiers `data/` et `models/` doivent exister en local : ils sont montés en lecture seule.

## API

| Méthode | Route | Description |
|---|---|---|
| GET | `/health` | État du service |
| GET | `/batiments` | Liste des bâtiments disponibles |
| GET | `/prevision/{batiment}?jour=AAAA-MM-JJ` | Prévision horaire d'une journée |

## Qualité

```powershell
python -m pytest    # tests automatisés
ruff check .        # analyse statique
```

GitHub Actions exécute ces vérifications et construit l'image Docker à chaque pull request.

## Organisation du projet

| Dossier | Contenu |
|---|---|
| `monprojet/` | Code Python et API |
| `ui/` | Interface Streamlit |
| `tests/` | Tests automatisés |
| `notebooks/` | Exploration et préparation des données |
| `docs/` | Étude de conception et décisions d'architecture (`docs/adr/`) |

## Limites

- La démonstration porte sur des journées de 2017, il ne s'agit pas d'une prévision en temps réel.
- La météo utilisée pour le jour prévu est la météo mesurée, et non une prévision météo.

## Perspectives

Un assistant RAG dédié à l'efficacité énergétique est prévu dans une phase ultérieure.