# ADR 004 : suivi des entraînements et des données

- MLflow enregistre paramètres, métriques, modèle et empreinte des données.
- DVC versionne data/sensors.csv ; Git ne garde que le fichier .dvc.
- C=1 (valeur par défaut) est conservé sauf gain net de rappel.
