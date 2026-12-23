# Prévision de la consommation électrique de bâtiments

Application de prévision horaire de la consommation électrique du lendemain, avec API REST et interface web.

Projet du cours **Développement et déploiement d'applications intelligentes** 

**Groupe :** 4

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

Les dossiers `data/` et `models/` ne sont pas dans Git : ils sont versionnés avec DVC (voir la section « Données et modèles (DVC) »). Le fichier `bdg2_elec_clean.parquet` se récupère avec `dvc pull` et se place dans `data/processed/`.

## Installation

Prérequis : Python 3.11 et Git. Toutes les commandes s'exécutent depuis le dossier `projet/`.

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1      # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
```

Puis récupérer les données et le modèle : voir « Données et modèles (DVC) ».

## Données et modèles (DVC)

Git ne garde que de petits fichiers pointeurs (`data.dvc`, `models.dvc`). Les vrais fichiers sont dans un stockage partagé : le dossier OneDrive `dvc-stockage-batiments`.

### Récupérer les données et le modèle (une seule fois)

1. Dans OneDrive web, ouvrir le dossier partagé et choisir « Ajouter un raccourci à Mes fichiers ».
2. Vérifier le chemin réel du dossier :

```powershell
Test-Path "$env:OneDrive\dvc-stockage-batiments"    # doit afficher True
```

3. Depuis `projet/` :

```powershell
dvc remote modify --local stockage url "$env:OneDrive\dvc-stockage-batiments"
dvc pull
```

L'option `--local` garde le chemin sur votre PC : il n'est pas envoyé sur Git. Si le chemin vérifié à l'étape 2 est différent, utiliser celui-là.

Après chaque `git pull` qui modifie `data.dvc` ou `models.dvc`, relancer `dvc pull`.

### Modifier les données ou le modèle

Ne jamais faire `git add data/` ni `git add models/`. Pour les données :

```powershell
dvc add data
git add data.dvc
git commit -m "Met à jour les données"
dvc push
git push
```

Même méthode pour le modèle, avec `models` et `models.dvc`. Le `dvc push` se fait toujours **avant** le `git push`, sinon les autres membres ne pourront pas récupérer les fichiers.

### Ajouter un gros fichier (corpus ou index RAG)

Les gros fichiers vont dans DVC et non dans Git. Pour un nouveau dossier, par exemple `rag_index/` :

```powershell
dvc add rag_index
git add rag_index.dvc .gitignore
git commit -m "Versionne rag_index avec DVC"
dvc push
git push
```

Si une règle du `.gitignore` ignore déjà ce dossier, la retirer avant `dvc add`. Les clés d'API vont dans `.env`, jamais dans Git.

## Utilisation

### 1. Entraîner le modèle

```powershell
python -m monprojet.train           # comparaison sur la validation
python -m monprojet.train --test    # évaluation finale sur 2017 et sauvegarde du modèle
```

L'évaluation finale ne doit être lancée qu'une seule fois. Le modèle sauvegardé est ensuite versionné avec DVC (voir plus haut).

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

Les dossiers `data/` et `models/` doivent exister en local (après un `dvc pull`) : ils sont montés en lecture seule.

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