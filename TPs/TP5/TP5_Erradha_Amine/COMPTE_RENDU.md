# Compte rendu · TP5 : MLflow et DVC

**Membre :** Amine Erradha · **Date :** 11/16/2026

## Essais MLflow (seuil 0,3)
```
C=0.01: {'accuracy': 0.908, 'recall': 0.691, 'precision': 0.653}
C=0.1: {'accuracy': 0.905, 'recall': 0.75, 'precision': 0.626}
C=1.0: {'accuracy': 0.904, 'recall': 0.75, 'precision': 0.622}
C=10.0: {'accuracy': 0.903, 'recall': 0.75, 'precision': 0.618}
```
Interface : `mlflow ui --backend-store-uri sqlite:///mlflow.db`.

## DVC
`dvc add data/sensors.csv` puis `dvc push` vers un stockage local.
Note : le dépôt du groupe doit ignorer ce dossier .dvc s'il est initialisé à la racine ; sinon utiliser `dvc init --subdir`.

## Compréhension
1. Git versionne le code, DVC les fichiers de données, MLflow les entraînements.
2. `--local` garde un chemin propre à ma machine hors de Git ; partager demande un stockage commun.
3. Code (Git et wheel), modèle (MLflow), données (DVC).

## Tests (Linux, Python 3.12)
```
31 passed, 1 warning in 2.32s
```

## Git
Pull request : branche `tp5/erradha-amine` (PR à ouvrir : https://github.com/rania-532/Prevision_consommation_electrique_batiments/pull/new/tp5/erradha-amine) · Tag tp5 : oui (présent sur GitHub) · Relecture : en attente

## Ce qui reste flou
Rien de particulier.
