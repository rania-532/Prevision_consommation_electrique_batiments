# ADR 006 : déployer l'image publiée par la CI, avec le modèle à part

Date : 30/11/2026 · Auteurs : Ayman Mahboub

## Contexte

MaintAI doit tourner sur un PC de déploiement qui n'a ni Python ni le code source, seulement Docker. Il faut pouvoir y installer une nouvelle version en une commande et revenir en arrière en quelques secondes si elle pose problème. Seule une version qui a passé les tests doit pouvoir y arriver.

## Options étudiées

1. **Construire l'image sur le PC de déploiement** (`docker compose up --build`, comme au TP6). Rien à publier. En contrepartie, il faut le code source et le `Dockerfile` sur ce PC, et l'image construite n'est pas celle que la CI a testée. Le retour arrière demande un `git checkout` suivi d'un nouveau build.
2. **Publier l'image depuis la CI sur ghcr.io, pour chaque tag `v*`, et la télécharger sur le PC de déploiement** (`deploy/compose.yaml`, sans `build`). L'image déployée est exactement celle qui a passé les tests (job `image` lié à `test` par `needs`). La version se choisit dans `.env` (`MAINTAI_IMAGE`). Il faut en revanche un registre, des droits d'écriture (`packages: write`) et, si l'image est privée, un `docker login` sur le PC.
3. **Mettre le modèle dans l'image publiée.** Une seule pièce à livrer, mais chaque réentraînement imposerait une nouvelle image et un nouveau tag. Cette option revient sur le découplage choisi dans l'ADR 005.

## Décision

Option 2. À chaque tag `v*`, GitHub Actions construit l'image et la publie sous `ghcr.io/rania-532/maintai:<tag>`, après un job `test` vert, avec le `GITHUB_TOKEN` du run et aucun mot de passe écrit. Exemple : `ghcr.io/rania-532/maintai:v0.5.0` ([run 46415676666](https://github.com/rania-532/Prevision_consommation_electrique_batiments/actions/runs/46415676666)).

Le modèle et les données ne sont pas dans l'image (ADR 005). Ils viennent de l'artefact `maintai-modele` du run de CI (`models/`, `data/sensors.csv`) et sont montés en volumes en lecture seule. La clé API reste dans le `.env` du PC de déploiement.

Le PC de déploiement contient seulement `compose.yaml`, `.env`, `models/` et `data/`. On lance avec `docker compose up -d`. **Retour arrière :** remettre l'ancien tag dans `MAINTAI_IMAGE`, puis relancer `docker compose up -d`.

## Conséquences

- **Ce qui est plus simple :** mise à jour et retour arrière en une commande. Mesuré en local : 12,1 s pour passer de 0.5.0 à 0.4.0, 8,8 s pour revenir à 0.5.0, 8,4 s pour un nouveau retour arrière, car l'ancienne image est déjà en cache. La version en service se lit dans `/docs`.
- **Ce qui est plus difficile :** l'image et le modèle sont versionnés séparément. Il faut noter quel artefact `maintai-modele` va avec quel tag, et garder l'ancien dossier `models/` pour un retour arrière complet. L'image publiée sur ghcr.io est privée par défaut : il faut la rendre publique ou faire `docker login ghcr.io` sur le PC de déploiement.
- **À surveiller :**
  - les journaux de l'API (`docker compose logs api`) et `GET /stats` pour les erreurs 5xx ;
  - la dérive des entrées avec `docker compose exec api python -m maintai.drift`. Avec 50 relevés 15 °C plus chauds, on mesure un écart de 1,48 sur `temperature_c` et le code de sortie vaut 1 ;
  - le seuil d'alerte : l'ADR 004 retient `MAINTAI_THRESHOLD=0.2`, mais `deploy/.env.example` ne le fixe pas. Sans cette ligne dans `.env`, l'API utilise la valeur par défaut, 0.3.
