# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G2  ·  **Membres :** AYMAN MAHBOUB  ·  **Date :** 30/11/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TPs/TP7/tp7_ayman_mahboub`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt `rania-532/Prevision_consommation_electrique_batiments`.
Le projet lui-même est dans `TPs/TP7/tp7_ayman_mahboub/`, d'où `working-directory: TPs/TP7/tp7_ayman_mahboub` dans le fichier.

Dernière ligne de `python -m pytest` après la mise en place :

```
50 passed in 35.62s
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TPs/TP7/tp7_ayman_mahboub

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TPs/TP7/tp7_ayman_mahboub/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: pytest
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            TPs/TP7/tp7_ayman_mahboub/models/
            TPs/TP7/tp7_ayman_mahboub/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/rania-532/Prevision_consommation_electrique_batiments/actions/runs/46396113783 (PR #45) |
| durée | 1 min 12 s |
| étape en échec | `Run pytest` (job `test`) ; installation, `ruff`, données et entraînement étaient verts |
| étapes et job « skipped » | l'étape `upload-artifact` du job `test`, et tout le job `image` (il dépend de `test` par `needs`) |
| tests en échec (journal de l'étape rouge) | 5 tests de `tests/test_monitoring.py` : `test_each_request_is_logged_with_its_status_and_duration` (StopIteration), `test_stats_count_requests_and_server_errors` (assert 0 == 0 + 3), `test_each_prediction_is_written_to_the_log` (FileNotFoundError `predictions.jsonl`), `test_hotter_machines_drift_on_temperature_only` (assert False), `test_drift_command_exit_code` (assert 0 == 1). Le code de surveillance du sprint 2 n'était pas encore écrit. |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Rien : aucun workflow, aucun run. GitHub ne lit les workflows que dans `.github/workflows/` **à la racine du dépôt** ; un dossier `.github` placé dans un sous-dossier est un dossier ordinaire, ignoré. Le test `test_ci.py` le vérifie (il cherche `ci.yml` à côté du `.git`).

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Parce que `main` deviendrait cassé pour tout le monde : les autres branches partent d'un code qui ne passe pas les tests, et on ne sait plus si un nouvel échec vient de leur travail ou de l'ancien. C'est ce qui est arrivé avec la PR #45, fusionnée rouge : le run du push sur `main` a échoué, et il a fallu une seconde PR (#46) pour le réparer. De plus, avec une PR rouge, le job `image` ne tourne pas : rien ne serait publié.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
2026-11-30 11:20:03,110 INFO GET /health 200 17.3 ms
2026-11-30 11:20:05,649 INFO POST /v1/predict 200 53.2 ms
INFO:     172.22.0.1:50934 - "POST /v1/predict HTTP/1.1" 401 Unauthorized
```

Réponse de `GET /stats` après vos essais :

```
{"requests":102,"errors":0,"mean_latency_ms":54.3,"by_status":{"200":101,"401":1}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` | 50 relevés : temperature_c 0.02 ok, vibration_mm_s 0.06 ok, load_pct 0.02 ok, runtime_hours 0.12 ok · « Pas de dérive. » | 0 |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | 100 relevés : **temperature_c 0.76 DÉRIVE**, vibration_mm_s 0.03 ok, load_pct 0.04 ok, runtime_hours 0.13 ok | 1 |

Remarque : la seconde mesure porte sur les 100 relevés du journal (50 normaux + 50 chauds). L'écart de 15 °C (1,5 σ) est donc dilué de moitié, d'où 0.76 et pas 1.5. Le nombre d'alertes passe de 10 à 19 sur 50.

Le run de la pull request après le sprint 2 : lien, durée, résultat.

https://github.com/rania-532/Prevision_consommation_electrique_batiments/actions/runs/46400445909 (PR #46) · 2 min 39 s · **vert** : job `test` réussi (50 tests), job `image` réussi (`docker build`, étape de publication sautée car ce n'est pas un tag).

## 4. Sprint 3 : publier et déployer

> **Conditions du test.** Le déploiement a été simulé sur mon PC, dans un **dossier temporaire** qui joue le rôle du PC de déploiement. Ce dossier contient seulement `compose.yaml` (copié de `deploy/`), `.env`, `models/` et `data/` : il n'y a ni Python ni code source. Pour ces essais, l'image `maintai:v0.5.0` a été construite localement à partir du même code que celle publiée ensuite sur ghcr.io. Le port 8000 étant occupé par un autre projet, les ports utilisés sont 8010 (API) et 8511 (interface).

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
Image publiée : ghcr.io/rania-532/maintai:v0.5.0
```

Run du tag `v0.5.0` (jobs `test` et `image` verts, étape « Publier l'image » réussie) :
https://github.com/rania-532/Prevision_consommation_electrique_batiments/actions/runs/46415676666
Vérification : `docker pull ghcr.io/rania-532/maintai:v0.5.0` télécharge bien l'image.

Sur le PC de déploiement (prénom du membre : Ayman, test local), sortie de `docker compose ps` :

```
NAME                   IMAGE            STATUS         PORTS
maintai-deploy-api-1   maintai:v0.5.0   Up 4 seconds   0.0.0.0:8010->8000/tcp, [::]:8010->8000/tcp
maintai-deploy-ui-1    maintai:v0.5.0   Up 4 seconds   0.0.0.0:8511->8501/tcp, [::]:8511->8501/tcp
```

| Essai (même PC, dossier de déploiement temporaire) | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://localhost:8010/health` | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://localhost:8511` | HTTP 200, page affichée |
| `simulate --url ... --hotter 15` | `python -m maintai.simulate --url http://localhost:8010 --key ... --hotter 15` | `50 relevés envoyés à http://localhost:8010 : 16 alertes` |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```
Code de sortie : 1.

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Sur le PC de déploiement, le journal `logs/predictions.jsonl` est neuf : il ne contient **que** les relevés chauds envoyés par `simulate --hotter 15`. La moyenne n'est pas diluée par des relevés normaux, comme au sprint 2 (50 normaux + 50 chauds). L'écart est donc proche de 15 / 10 = 1,5 écart-type (mesuré : 1.48), au lieu de 0.76.

Mise à jour puis retour arrière (on change `MAINTAI_IMAGE` dans `.env`, puis `docker compose up -d` ; durée jusqu'à ce que `/health` réponde) :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `maintai:0.4.0` | 0.4.0 | 12,1 s |
| version 2 | `maintai:v0.5.0` | 0.5.0 | 8,8 s |
| retour arrière | `maintai:0.4.0` | 0.4.0 | 8,4 s |

Le retour arrière ne prend que quelques secondes : l'ancienne image est déjà sur la machine, il suffit de recréer les conteneurs. Le modèle et les données ne bougent pas, puisqu'ils sont montés en volumes.

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut : Docker, `deploy/compose.yaml`, un `.env` (copié de `deploy/.env.example`, avec `MAINTAI_IMAGE` et la clé API), et l'artefact `maintai-modele` de la CI (`models/` et `data/sensors.csv`).
Il n'y a **pas** : Python, le code source, `requirements.txt`, le dépôt Git, ni le `Dockerfile`. L'image est téléchargée depuis ghcr.io, pas construite.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Nos PC, les runners GitHub, n'importe quelle machine avec Docker | Un cluster Kubernetes (sur site ou cloud) | Le cloud Microsoft Azure |
| Ce qu'il faut installer ou payer | Outils libres et gratuits ; GitHub Actions gratuit pour un petit dépôt | Gratuit mais un cluster Kubernetes à installer et administrer : coût humain élevé | Abonnement Azure, paiement à l'usage (calcul, stockage, endpoints) |
| Suivi des expériences | MLflow (local : `mlflow.db`, `mlruns/`) | Kubeflow Pipelines + métadonnées (souvent couplé à MLflow) | Intégré (jobs, métriques, registre de modèles ; compatible MLflow) |
| Pipeline d'entraînement planifié | À la main ou via un workflow GitHub Actions (`schedule:`) | Natif : pipelines en conteneurs, planifiables, parallélisables | Natif : pipelines et planifications dans le portail ou le SDK |
| Mise en service du modèle | Image Docker + `docker compose` sur un PC | KServe sur Kubernetes (montée en charge automatique) | Endpoints gérés (online / batch), scalables |
| Surveillance | Maison : journal, `/stats`, `maintai.drift` | À assembler (Prometheus, Grafana, outils de dérive) | Intégrée : Azure Monitor, détection de dérive des données |
| Quand ça vaut la complexité | Petite équipe, un modèle, une machine : notre cas | Beaucoup de modèles, d'équipes et de calcul, déjà sur Kubernetes | Entreprise déjà sur Azure, besoin de gouvernance et de scalabilité sans gérer l'infra |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Notre chaîne actuelle : un seul modèle, peu de requêtes, une machine. Elle est gratuite, nous la comprenons entièrement, et elle couvre déjà le suivi, les tests, la publication et la surveillance de base. Je changerais d'avis si l'on passe à plusieurs modèles ou plusieurs sites, avec des réentraînements fréquents et automatisés, ou une charge qui demande plusieurs machines. Ce serait alors Azure ML si l'entreprise est déjà chez Microsoft, ou Kubeflow si elle a une équipe qui gère Kubernetes.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image (code et bibliothèques) est publiée par la CI sur ghcr.io pour chaque tag `v*` et téléchargée par `docker compose up -d`, tandis que le modèle et les données viennent de l'artefact `maintai-modele` de la CI et sont montés en volumes. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE` (`.env`) puis on relance `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie, sur une machine neuve et à chaque push ou PR, que le projet s'installe, respecte le lint (`ruff`), s'entraîne, passe les tests (`pytest`) et que l'image Docker se construit. Elle ne vérifie pas ce que les tests ne couvrent pas, ni la qualité du modèle sur des données réelles, ni le fonctionnement sur la machine de déploiement (réseau, `.env`, volumes), ni la dérive en production.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Un tag marque une version choisie et stable, avec un nom fixe (`v0.5.0`) qu'on peut déployer et retrouver pour un retour arrière. Publier à chaque push remplirait le registre d'images intermédiaires sans nom utile, et une version de travail pourrait partir en production.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   Du `GITHUB_TOKEN`, un jeton temporaire créé automatiquement par GitHub pour chaque run et lu via `${{ secrets.GITHUB_TOKEN }}`. Ses droits sont fixés par `permissions:` (`packages: write`), et il expire à la fin du run.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le niveau 3, le modèle : le journal `logs/predictions.jsonl` analysé par `python -m maintai.drift`. Il voit si les entrées s'éloignent des données d'entraînement, et on peut suivre la part d'alertes. Le niveau 1 (`/health`) et le niveau 2 (codes, durées, `/stats`) ne voient que la réponse du service, pas la justesse des prédictions.

## 8. Le rendu Git

- Lien de la pull request : https://github.com/rania-532/Prevision_consommation_electrique_batiments/pull/45 (projet et CI), puis https://github.com/rania-532/Prevision_consommation_electrique_batiments/pull/46 (correctif du sprint 2)
- La CI est verte sur la pull request : oui (PR #46 ; la #45 était rouge)
- Le tag `tp7` existe sur GitHub : non (à créer)
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non (exclus par `.gitignore`)

## 9. Ce qui reste flou

- Le sprint 3 n'a été fait que sur un seul PC (dossier temporaire, image construite localement). L'image est publiée sur ghcr.io ; il reste à refaire les essais depuis un autre PC du réseau (`http://<IP>:8000`), avec `MAINTAI_IMAGE=ghcr.io/rania-532/maintai:v0.5.0`.
- Comment lier proprement une version de l'image à une version du modèle (artefact de CI ou registre MLflow) pour que le retour arrière ramène les deux ensemble.
- Combien de relevés reçus il faut réellement pour juger une dérive (le seuil de 30 relevés et la limite de 0,5 écart-type sont des choix arbitraires).
