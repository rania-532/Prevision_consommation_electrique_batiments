# ADR 005 : Contenu de l'image Docker de MaintAI

Date : 23/11/2026 · Auteurs : Imane Nadif

## Contexte
MaintAI doit tourner sur un serveur où personne ne prépare de `.venv`, et la même image doit servir à chaque version du modèle. Il faut décider ce qui entre dans l'image (modèle, données, fichiers de travail) et ce qui reste dehors.

## Options étudiées

**Décision 1 : où met-on le modèle ?**
1. Modèle dans l'image (`COPY models ./models`) : l'image est autonome, un seul objet à livrer. Mais chaque réentraînement oblige à reconstruire et republier l'image, et le modèle est figé dedans.
2. Modèle fourni par un volume (`-v ./models:/app/models:ro`) : on change de modèle sans reconstruire l'image, le code (rarement modifié) et le modèle (souvent modifié) sont séparés. Mais il faut penser au volume au lancement : sans lui, l'API répond `model_loaded: false` et `503` (testé au sprint 1).

**Décision 2 : que laisse-t-on dehors avec `.dockerignore` ?**
1. Tout copier dans l'image : plus simple à écrire. Mais l'image grossit, le cache est invalidé plus souvent, et le secret `.env` risque d'être embarqué dans une image partageable.
2. Exclure `.venv/`, `data/`, `models/`, `.env`, `mlflow.db`, `mlruns/`, `.dvc/`, `tests/`, `.git/` : image plus légère, build plus rapide, aucun secret. En contrepartie, ces éléments doivent être fournis au lancement (volumes, `--env-file`).

## Décision
Le modèle arrive par un volume en lecture seule, et le `.dockerignore` exclut données, modèle, secret, outils MLflow/DVC, tests et dossiers locaux. La raison principale : le code et les bibliothèques changent à chaque version, tandis que le modèle et les données changent sans nouveau code (MLOps), et un secret ne doit jamais entrer dans une image qu'on peut partager.

## Conséquences
- Facilite : un réentraînement ne demande aucun nouveau build ; le build avec cache prend 2,8 s au lieu de 164,4 s quand seul le code change ; l'image (1,13 Go) ne contient ni secret ni données.
- Rend plus difficile : il faut fournir `models/` (volume), `data/` et `.env` à chaque lancement ; l'oubli du volume donne une API démarrée mais sans modèle.
- À surveiller : la version de scikit-learn doit rester figée (`==1.8.0`) pour que le modèle se charge ; un `docker compose up` sans `models/` ou sans `.env` échoue.