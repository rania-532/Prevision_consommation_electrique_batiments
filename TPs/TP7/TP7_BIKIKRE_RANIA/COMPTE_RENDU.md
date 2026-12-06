# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :*4* …  ·  **Membre :*Rania Bikikre* …  ·  **Date :*30/11/2026* …


---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

D:\S9\DevAppInT\Maintai-TP7\.github\workflows\ci.yml

Dernière ligne de `python -m pytest` après la mise en place :

```
============= 8 failed, 42 passed, 4 warnings in 31.30s =============
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml

# Intégration continue de MaintAI (TP7).
# GitHub ne lit ce fichier qu'à la racine du dépôt.

name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP/TP7_BIKIKRE_RANIA

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5

      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7_BIKIKRE_RANIA/requirements.txt

      # Installer les dépendances et le package
      - run: python -m pip install -r requirements.txt
      - run: python -m pip install -e .

      # Vérifier la qualité du code
      - run: ruff check maintai tests ui

      # Générer les données et entraîner le modèle
      - run: python -m maintai.dataset
      - run: python -m maintai.train

      # Exécuter les tests
      - run: python -m pytest

      # Publier les artefacts produits
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            TP/TP7_BIKIKRE_RANIA/models/
            TP/TP7_BIKIKRE_RANIA/data/sensors.csv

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
| lien du run (onglet Actions) |https://github.com/rania-532/Maintai-TP7/actions/runs/46482107671/job/142071913259?pr=1 |
| durée | 1m 42s|
| étape en échec | Run python -m pytest|
| étapes et job « skipped » |étapes: Run actions/upload-artifact@v6 Post Run actions/setup-python@v6 et job: image|
| tests en échec (journal de l'étape rouge) | =========================== short test summary info ============================
FAILED tests/test_monitoring.py::test_each_request_is_logged_with_its_status_and_duration - StopIteration
FAILED tests/test_monitoring.py::test_stats_count_requests_and_server_errors - assert 0 == (0 + 3)
FAILED tests/test_monitoring.py::test_each_prediction_is_written_to_the_log - FileNotFoundError: [Errno 2] No such file or directory: '/tmp/pytest-of-runner/pytest-0/maintai0/logs/predictions.jsonl'
FAILED tests/test_monitoring.py::test_hotter_machines_drift_on_temperature_only - assert False
FAILED tests/test_monitoring.py::test_drift_command_exit_code - assert 0 == 1
 +  where 0 = drift_main()|


**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Aucun workflow défini dans ce fichier ne sera détecté ni exécuté par GitHub Actions. L'onglet Actions ne montrera donc pas de run correspondant à ce workflow.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une Pull Request rouge signifie qu'au moins une étape du workflow a échoué. Cela peut indiquer que le code ne respecte pas les contrôles qualité ou que certains tests ne passent pas.

Il ne faut donc pas la fusionner immédiatement, car cela reviendrait à intégrer dans la branche principale du code qui n'a pas validé les contrôles prévus.

Il faut d'abord examiner les journaux, identifier les erreurs, corriger les problèmes et relancer le workflow. La fusion doit intervenir lorsque les vérifications attendues sont satisfaites.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
(.venv) PS D:\S9\DevAppInT\Maintai-TP7\TP\TP7_BIKIKRE_RANIA> docker compose logs api
api-1  | INFO:     Started server process [1]
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
```

Réponse de `GET /stats` après vos essais :

```
{
  "requests": 104,
  "errors": 0,
  "mean_latency_ms": 47.4,
  "by_status": {
    "200": 104
  }
}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` |Pas de dérive. | 0|
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.| 1|

Le run de la pull request après le sprint 2 : lien, durée, résultat.

lien:https://github.com/rania-532/Maintai-TP7/actions/runs/46529797235/job/142240389656?pr=1
durée:2m 37s
résultat: 1 artifact maintai-modele, test et image passent

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/rania-532/maintai:v0.5.0```

Sur le PC de déploiement (prénom du membre :rania), sortie de `docker compose ps` :

```
NAME                      IMAGE                              COMMAND                  SERVICE   CREATED          STATUS          PORTS
tp7_bikikre_rania-api-1   ghcr.io/rania-532/maintai:v0.5.0   "uvicorn maintai.api…"   api       20 seconds ago   Up 14 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp7_bikikre_rania-ui-1    ghcr.io/rania-532/maintai:v0.5.0   "python -m streamlit…"   ui        17 seconds ago   Up 13 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://<IP>:8000/health` |{
  "status": "ok",
  "model_loaded": true
} |
| l'interface Streamlit | `http://<IP>:8501` | Interface |
| `simulate --url ... --hotter 15` | |50 relevés envoyés à http://localhost:8000 : 19 alertes |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
150 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.02   DÉRIVE
  vibration_mm_s   écart  0.01   ok
  load_pct         écart  0.05   ok
  runtime_hours    écart  0.13   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

La simulation a envoyé 50 relevés supplémentaires avec une augmentation artificielle de température de 15 °C. Le modèle a signalé 19 alertes.

La détection de dérive a ensuite analysé 150 relevés, comparés aux 5 000 relevés d'entraînement. Une dérive a été détectée sur la variable `temperature_c`, avec un écart de 1.02. Les autres variables restent dans les limites normales.

L'écart est supérieur à celui observé au Sprint 2 (0.76), car le journal contient maintenant davantage de relevés artificiellement réchauffés. Au Sprint 2, 50 relevés chauds avaient été ajoutés après les 50 relevés normaux. Au Sprint 3, 50 nouveaux relevés chauds ont été ajoutés à cet historique, ce qui accentue l'écart entre la distribution observée et celle des données d'entraînement.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 |ghcr.io/rania-532/maintai:v0.5.0|0.5.0 |7 min  |
| version 2 | ghcr.io/rania-532/maintai:v0.5.1|0.5.1 |4 min 47s |
| retour arrière |ghcr.io/rania-532/maintai:v0.5.0 |0.5.0 | 6s|

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Le PC de déploiement doit disposer de Docker avec Docker Compose, d'une connexion Internet pour récupérer l'image depuis GitHub Container Registry (GHCR), du fichier `.env` contenant la clé API et des fichiers nécessaires au fonctionnement de l'application, notamment le modèle entraîné dans `models/` et les données de référence dans `data/`.

En revanche, il n'a pas besoin de Python, d'un environnement virtuel (`.venv`), des dépendances installées localement avec pip, du code source du projet ni des outils nécessaires à l'entraînement du modèle, car l'application et ses dépendances sont déjà intégrées dans l'image Docker.


## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow et Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, GitHub Actions) | Kubeflow | Azure Machine Learning |
|---|---|---|---|
| **Où ça tourne** | Principalement sur une machine locale ou un serveur disposant de Docker. GitHub Actions exécute les tests et la publication dans le cloud GitHub. | Sur un cluster Kubernetes, local ou dans le cloud. | Sur la plateforme cloud Microsoft Azure, avec possibilité de lancer certains traitements depuis un environnement local. |
| **Ce qu'il faut installer ou payer** | Outils open source à installer (MLflow, DVC, Docker). GitHub Actions propose un quota gratuit, puis une facturation selon l'utilisation. Il faut disposer d'une machine ou d'un serveur pour l'hébergement. | Kubeflow est open source, mais nécessite Kubernetes et des ressources d'infrastructure. L'exploitation et la maintenance demandent des compétences et peuvent engendrer des coûts importants. | Service cloud nécessitant un compte Azure. La facturation dépend notamment du calcul, du stockage et des ressources utilisées. |
| **Suivi des expériences** | MLflow enregistre les paramètres, les métriques et les artefacts des expériences. DVC permet de versionner les données et de faciliter la reproductibilité. | Suivi des exécutions et des expériences grâce à ses composants et à ses intégrations, notamment avec des outils de suivi comme MLflow. | Suivi centralisé des expériences, des paramètres, des métriques et des modèles, avec intégration de MLflow. |
| **Pipeline d'entraînement planifié** | Possible avec GitHub Actions et les déclencheurs planifiés (*schedule*). DVC permet également de définir des pipelines reproductibles. | Oui. Kubeflow Pipelines permet de construire, exécuter et planifier des workflows ML complexes. | Oui. Azure ML permet de créer des pipelines d'entraînement et de les déclencher selon différents événements ou calendriers. |
| **Mise en service du modèle** | Docker empaquette l'application et ses dépendances. L'image est publiée dans GitHub Container Registry (GHCR), puis exécutée sur un serveur avec Docker Compose. | Déploiement sur Kubernetes, avec gestion des services et possibilité de faire évoluer les ressources selon les besoins. | Déploiement sur des endpoints managés en temps réel ou en traitement par lots. |
| **Surveillance** | Logs applicatifs, métriques de l'API, latence, erreurs et détection de dérive des données. La surveillance nécessite de configurer les indicateurs et les alertes. | Surveillance possible grâce aux outils de monitoring intégrables à Kubernetes et à l'écosystème Kubeflow. | Outils intégrés de surveillance des endpoints, des performances et de la dérive, selon les fonctionnalités configurées. |
| **Quand ça vaut la complexité** | Pour les petits et moyens projets, les équipes réduites et les déploiements sur une ou quelques machines. | Pour les projets complexes nécessitant des pipelines distribués, plusieurs équipes, des entraînements à grande échelle et une infrastructure Kubernetes. | Pour les organisations qui souhaitent une plateforme MLOps managée, une infrastructure cloud évolutive et une intégration avec l'écosystème Azure. |

### Recommandation pour MaintAI

Pour MaintAI, nous recommandons de conserver notre chaîne actuelle basée sur MLflow, DVC, Docker et GitHub Actions. Elle répond aux besoins du projet : suivi des expériences, versionnement des données et du modèle, tests automatisés, construction et publication de l'image Docker, déploiement de l'API et surveillance de son fonctionnement.

Cette architecture présente également l'avantage de limiter la complexité technique et de conserver une certaine indépendance vis-à-vis d'un fournisseur cloud.

Nous envisagerions Kubeflow si MaintAI devait gérer plusieurs pipelines complexes, des entraînements distribués sur plusieurs machines ou un grand nombre de modèles et de services. Nous envisagerions Azure ML si le projet devait évoluer vers une infrastructure cloud managée, avec des besoins importants en calcul, en déploiement à grande échelle et en centralisation de la surveillance.

Ainsi, le choix d'une plateforme plus complète dépendrait de l'évolution réelle des besoins, du volume de données, du nombre d'utilisateurs et des contraintes d'exploitation, plutôt que d'une recherche de complexité supplémentaire.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image de l'application est récupérée depuis GitHub Container Registry (GHCR) à l'aide de Docker Compose, tandis que le modèle entraîné et les données nécessaires sont fournis sur le PC de déploiement dans les dossiers montés dans les conteneurs. En cas de problème après une mise à jour, il suffit de modifier `MAINTAI_IMAGE` pour sélectionner le tag de l'ancienne version, puis de relancer `docker compose pull` et `docker compose up -d` afin de revenir à la version précédente.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
 L'intégration continue vérifie automatiquement la qualité du code à travers les tests, l'analyse statique avec Ruff, l'exécution du pipeline de génération des données et de l'entraînement, ainsi que la construction de l'image Docker. Elle ne garantit pas que l'application fonctionnera correctement dans tous les environnements réels ni que les prédictions seront toujours pertinentes avec de nouvelles données.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
L'image est publiée uniquement lorsqu'un tag correspondant au motif `v*` est créé afin de publier des versions identifiées et stables de l'application. Cela évite de publier une nouvelle image à chaque modification du code et permet de conserver des versions précises pour le déploiement et le retour arrière.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
  L'authentification à GitHub Container Registry utilise le secret automatique `GITHUB_TOKEN`, fourni par GitHub Actions pendant l'exécution du workflow. Ce jeton est transmis à la commande `docker login` sans être écrit directement dans le fichier `ci.yml`.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   La surveillance de la qualité des prédictions et de la dérive des données (data drift) peut détecter ce problème. Contrairement au contrôle de disponibilité (`/health`), elle analyse les données reçues et peut signaler un changement de leur distribution susceptible de dégrader les prédictions.

## 8. Le rendu Git

- Lien de la pull request :https://github.com/rania-532/Maintai-TP7/pull/1
- La CI est verte sur la pull request : oui 
- Le tag `tp7` existe sur GitHub :  non
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ?  non

## 9. Ce qui reste flou

…
