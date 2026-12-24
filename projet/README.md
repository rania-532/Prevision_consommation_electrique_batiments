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
                                    │
                                    └──>  Assistant RAG : index du corpus + Ollama (port 11434)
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

Créer le fichier `.env` et y remplacer les trois clés d'exemple :

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(24))"    # une clé par rôle
```

Pour l'assistant, installer [Ollama](https://ollama.com), puis :

```powershell
ollama pull qwen3-embedding:0.6b
ollama pull qwen2.5:1.5b
python -m monprojet.rag.index    # construit index/ (plusieurs minutes sans carte graphique)
```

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

### Ajouter un gros fichier

Le corpus RAG est petit (moins de 100 Ko) : il est dans Git. L'index (`index/`) n'est ni dans Git ni dans DVC : il se reconstruit avec `python -m monprojet.rag.index`.

Les gros fichiers vont dans DVC et non dans Git. Pour un nouveau dossier, par exemple `gros_dossier/` :

```powershell
dvc add gros_dossier
git add gros_dossier.dvc .gitignore
git commit -m "Versionne gros_dossier avec DVC"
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

Les dossiers `data/` et `models/` doivent exister en local (après un `dvc pull`) : ils sont montés en lecture seule. Le fichier `.env` doit exister. Ollama tourne sur la machine hôte, hors de Docker.

## API

La clé se transmet dans l'en-tête `X-API-Key`. Sans clé valide, l'API répond 401.

| Méthode | Route | Rôle minimal | Description |
|---|---|---|---|
| GET | `/health` | aucun | État du service |
| GET | `/batiments` | lecteur | Liste des bâtiments disponibles |
| GET | `/prevision/{batiment}?jour=AAAA-MM-JJ` | lecteur | Prévision horaire d'une journée |
| POST | `/assistant` | lecteur | Question sur les documents, avec la prévision d'un jour en option |
| POST | `/assistant/reindexer` | admin | Reconstruit l'index du corpus |

Un lecteur interroge les documents publics. Un gestionnaire et un admin voient aussi les documents internes (ADR 010).

## Assistant documentaire (RAG)

L'assistant répond à partir des documents de `corpus/`, cite ses sources et refuse quand il ne trouve rien. Les sources et leurs licences sont dans `docs/sources-corpus.md`.

```powershell
python -m monprojet.rag.evaluate    # rappel, refus hors corpus, fuites (Ollama requis)
```

Pour ajouter un document : créer un fichier `.md` dans `corpus/` avec l'en-tête `acces` et `source`, l'inscrire dans le registre, puis reconstruire l'index. Sans en-tête, un document est considéré comme interne.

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
| `corpus/` | Documents de l'assistant |
| `rag_eval/` | Questions et attaques pour évaluer l'assistant |
| `docs/` | Étude de conception, sources du corpus et décisions d'architecture (`docs/adr/`) |

## Limites

- La démonstration porte sur des journées de 2017, il ne s'agit pas d'une prévision en temps réel.
- La météo utilisée pour le jour prévu est la météo mesurée, et non une prévision météo.

## Perspectives

Un assistant RAG dédié à l'efficacité énergétique est prévu dans une phase ultérieure.