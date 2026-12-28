# Compte rendu · TP6 : conteneuriser MaintAI

**Membre :** Erradha Amine · **Date :** 23/11/2026
## Fichiers
`Dockerfile`, `Dockerfile.ui`, `compose.yaml`, `.dockerignore`. Lancer : `docker compose up --build`.

**À FAIRE : construire et lancer sur ma machine (Docker indisponible lors de la préparation, non vérifié).**

## Compréhension
1. L'image est le modèle figé ; le conteneur en est une exécution.
2. Copier les dépendances avant le code réutilise le cache des couches.
3. Versions fixées : le modèle sérialisé dépend de la version de scikit-learn.
4. mlflow, dvc et pytest ne servent pas à l'exécution.
5. Sans le volume models, /health répond model_loaded=false et /v1/predict 503.
6. Avec --host 127.0.0.1, le serveur n'écoute que dans le conteneur : injoignable depuis l'hôte.
7. La clé est fournie au lancement, pour ne pas être lisible dans l'image.

## Tests (Linux, Python 3.12)
```
31 passed, 1 warning in 2.36s
```

## Git
Pull request : [À REMPLIR] · Tag tp6 : [À REMPLIR] · Relecture : [À REMPLIR]

## Ce qui reste flou
[À REMPLIR]
