# Guide MLflow, CI GitHub Actions et GHCR

Ce guide décrit les ajouts réalisés sans modifier les modèles, notebooks,
datasets ou pipelines existants.

## 1. MLflow

Le module `monprojet/mlflow_tracking.py` est un point d'entrée indépendant.
Il réutilise les modèles et métriques de `monprojet.train`, mais ne remplace
pas la commande historique d'entraînement.

### Installation

Depuis PowerShell, à la racine du projet :

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e ".[tracking]"
```

### Lancer le tracking

Les données préparées doivent être disponibles via DVC. Puis :

```powershell
mlflow server --host 127.0.0.1 --port 5000
```

Dans une autre fenêtre PowerShell :

```powershell
.venv\Scripts\Activate.ps1
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"
python -m monprojet.mlflow_tracking
```

Ouvrir ensuite [http://127.0.0.1:5000](http://127.0.0.1:5000). Le bouton
`prevision-batiments` affiche les runs, paramètres, MAE, RMSE, MAE en pourcentage
et les modèles enregistrés.

Pour l'évaluation finale sur 2017 :

```powershell
python -m monprojet.mlflow_tracking --test
```

Cette commande entraîne réellement les modèles et doit donc être lancée
volontairement, jamais automatiquement par la CI.

## 2. pyproject.toml

`pyproject.toml` apporte les métadonnées du projet, la compatibilité Python 3.11,
les dépendances principales, l'option MLflow, pytest et Ruff. `requirements.txt`
reste conservé et demeure compatible avec les commandes existantes.

Commandes utiles :

```powershell
python -m pip install -e ".[dev]"
ruff check .
python -m pytest -q
```

## 3. GitHub Actions

Le workflow `.github/workflows/ci.yml` exécute Ruff et pytest sur les pushes et
pull requests. Il construit aussi l'image Docker. La publication n'est activée
que pour un push sur `main`.

La CI n'exécute ni entraînement complet, ni indexation RAG, ni appel Ollama.
Elle ne dépend donc pas des datasets DVC ou d'un service Ollama.

## 4. GHCR

L'image publiée est :

```text
ghcr.io/rania-532/prevision_consommation_electrique_batiments
```

Le workflow utilise automatiquement `GITHUB_TOKEN`, sans secret ajouté dans le
repository. Dans `Settings > Actions > General`, vérifier que les workflows
peuvent écrire dans les packages si l'organisation l'impose.

Après un push sur `main`, aller dans l'onglet `Packages` du profil ou du
repository GitHub et ouvrir le package correspondant. Les tags `latest` et
`sha-...` doivent apparaître selon la branche et l'événement.

## 5. Vérification locale et Git

```powershell
python -m pip install -r requirements.txt
python -m pip install -e ".[dev]"
ruff check .
python -m pytest -q
docker build -t prevision-batiments:local .
git diff --check
```

Puis, après vérification :

```powershell
git status
git add pyproject.toml monprojet/mlflow_tracking.py .github/workflows/ci.yml GUIDE_MLFLOW_CI_GHCR.md GUIDE_SCREENSHOTS_GITHUB_ACTIONS.md
git commit -m "Ajoute MLflow CI et publication GHCR"
git push origin main
```

Si la branche distante n'est pas `main`, pousser vers la branche courante et
ouvrir une pull request. La publication GHCR se fera après fusion sur `main`.

