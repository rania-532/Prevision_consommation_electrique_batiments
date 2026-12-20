# ADR 006 : déploiement de MaintAI sur une autre machine

**Statut :** accepté · **Date :** 30/11/2026 · **Auteur :** Ayman Mahboub

## Contexte

MaintAI doit tourner sur un PC qui n'est pas celui du développeur, sans Python ni code source.
Le code évolue (nouvelles versions), le modèle est réentraîné, et il faut pouvoir revenir à la
version précédente rapidement si une mise à jour pose problème.

## Décision

- **L'image** est construite et publiée par la CI (GitHub Actions) sur `ghcr.io/rania-532/maintai:<tag>`,
  uniquement quand on pousse un tag `v*`. Elle contient le code et les bibliothèques, rien d'autre.
- **Le modèle et les données** ne sont pas dans l'image : ils viennent de l'artefact `maintai-modele`
  du run de CI (`models/`, `data/sensors.csv`) et sont montés en volumes, en lecture seule.
- **La clé API** est dans un `.env` local au PC de déploiement, jamais dans Git ni dans l'image.
- **Le PC de déploiement** n'a que Docker, `deploy/compose.yaml`, `.env`, `models/` et `data/`.
  `docker compose up -d` télécharge l'image (pas de `build`).
- **La version** se choisit par la variable `MAINTAI_IMAGE` dans `.env`.
  Retour arrière : remettre l'ancien tag dans `MAINTAI_IMAGE`, puis `docker compose up -d`.

## Conséquences

- (+) Déploiement et retour arrière en une commande, en quelques secondes (l'ancienne image est déjà en cache).
- (+) Une image publiée correspond exactement à un commit testé (la publication dépend du job `test` vert).
- (+) Aucun secret dans le dépôt : ghcr.io utilise le `GITHUB_TOKEN` fourni par GitHub au run.
- (−) Le modèle et l'image sont versionnés séparément : il faut noter quel artefact va avec quel tag.
- (−) Le retour arrière du modèle n'est pas automatique : il faut garder l'ancien dossier `models/`.

## Alternatives écartées

- **Construire l'image sur le PC de déploiement** (`docker compose up --build`) : il faudrait le code
  source et l'image ne serait plus celle qui a été testée.
- **Mettre le modèle dans l'image** : chaque réentraînement imposerait une nouvelle image ;
  on garde le découplage code / modèle choisi au TP6.
- **Kubeflow / Azure ML** : trop lourds pour un seul service et une seule machine (voir le compte rendu, partie 5).
