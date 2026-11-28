# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** G2   **Membres :** Imane Nadif   **Date :** 23/11/2026  **Heure:** 12:05

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Hello from Docker!

Client:
 Version:           29.3.1
 ...
Server: Docker Desktop 4.66.1 (222799)
 Engine:
  Version:          29.3.1
 ...

```

Dernière ligne de `python -m pytest` après la mise en place :

```
 5 failed, 33 passed, 6 warnings in 68.45s (0:01:08)
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
   Une image est le paquet figé et nommé (`maintai:0.4.0`), produit par `docker build` à partir du Dockerfile : système, Python, bibliothèques et code. Un conteneur est une copie de cette image qui tourne (`docker run`), isolée, avec ses propres fichiers, son réseau et ses processus. D'une seule image, on peut lancer autant de conteneurs qu'on veut.

2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   Chaque instruction crée une couche, et Docker réutilise les couches jusqu'à la première qui change. Les bibliothèques changent rarement mais s'installent lentement (83,5 s), alors que le code change souvent. Avec cet ordre, modifier le code ne refait pas `pip install` : le build est passé de 164,4 s à 2,8 s. Dans l'ordre inverse, chaque modification du code réinstallerait tout.

3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   Pour que l'image soit reproductible : même version à chaque build, sur tout PC et sur un serveur. Le modèle a été entraîné et sauvegardé avec cette version, et un modèle scikit-learn chargé avec une autre version peut donner des avertissements, des erreurs ou des résultats différents. Avec `>=1.5`, un build fait plus tard pourrait installer une autre version.

4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   L'image sert seulement à faire tourner l'API et l'interface. MLflow (suivi des expériences), DVC (versionnage des données) et pytest (tests) sont des outils d'entraînement et de développement, inutiles au lancement. Les exclure rend l'image plus légère, le build plus rapide et réduit la surface d'attaque.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
# Image de MaintAI : le code et ses bibliothèques, sans les données ni le modèle.
# Construire : docker build -t maintai:0.4.0 .

FROM python:3.11-slim

WORKDIR /app

COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY maintai ./maintai
COPY ui ./ui

ENV MAINTAI_MODELS_DIR=/app/models
ENV MAINTAI_DATA_PATH=/app/data/sensors.csv

EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 164,4 s| 1,13 Go|
| après une modification de `maintai/predict.py` |2,8 s |1,13 Go |

Que signifie `CACHED` dans le journal du second build ?

CACHED signifie que Docker a réutilisé une couche déjà construite, sans réexécuter l'instruction. Les couches avant COPY maintai (dont pip install, 83,5 s au premier build) n'ayant pas changé, elles viennent du cache. Seules les couches à partir du code modifié sont reconstruites, d'où un second build bien plus rapide (2,8 s au lieu de 164,4 s).

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` |200 : {"status":"ok","model_loaded":true} |
| `POST /v1/predict` sans clé |401 : {"detail":"Clé API absente ou invalide"} |
| `POST /v1/predict` avec la clé | 200 : {"failure_probability":0.9553,"alert":true,"threshold":0.3,"model_version":"2026-11-23T08:37:16Z"}|

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

ans l'option -v, /health répond 200 avec "model_loaded": false, et /v1/predict répond 503 : « Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API ». L'API démarre, mais elle ne trouve aucun modèle. Le dossier models/ n'est pas dans l'image : le .dockerignore l'exclut, et c'est voulu. Le modèle doit arriver au lancement par un volume (-v ...models:/app/models:ro). Sans volume, /app/models est vide dans le conteneur.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

Avec --host 127.0.0.1, docker logs test affiche « Uvicorn running on http://127.0.0.1:8000 », mais curl http://localhost:8002/health répond « Empty reply from server ». Dans un conteneur, 127.0.0.1 veut dire « ce conteneur seulement » : uvicorn n'accepte que les connexions venant de l'intérieur. Le port publié par -p 8002:8000 relie le PC au conteneur par son interface réseau externe, et uvicorn n'écoute pas dessus. Avec --host 0.0.0.0 (toutes les interfaces), la connexion de Docker est acceptée. C'est pourquoi le CMD du Dockerfile utilise 0.0.0.0.

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

```yaml
# MaintAI en deux conteneurs : l'API et l'interface Streamlit.
# Lancer : docker compose up --build      Arrêter : docker compose down

services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env                     # MAINTAI_API_KEY, comme au TP2
    ports:
      - "8000:8000"                    # PC:conteneur
    volumes:
      - ./models:/app/models:ro        # le modèle vient du PC, en lecture seule

  ui:
    image: maintai:0.4.0               # la même image que l'API
    command: ["python", "-m", "streamlit", "run", "ui/app.py",
              "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000 # le nom du service, pas localhost
    ports:
      - "8501:8501"                    # PC:conteneur
    volumes:
      - ./data:/app/data:ro            # les données du PC, en lecture seule
    depends_on:
      - api
```

Sortie de `docker compose ps` :

```
NAME        IMAGE           COMMAND                  SERVICE   CREATED          STATUS         PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       11 seconds ago   Up 9 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        10 seconds ago   Up 8 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

La barre latérale affiche http://api:8000. Cette valeur vient de la variable d'environnement MAINTAI_API_URL, définie dans compose.yaml (service ui) et lue par ui/app.py avec os.getenv. Sans cette variable, l'interface utiliserait http://localhost:8000.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
# avec http://api:8000/health
{"status":"ok","model_loaded":true}

# avec http://localhost:8000/health
httpx.ConnectError: [Errno 111] Connection refused
```

Dans un conteneur, `localhost` veut dire « ce conteneur seulement ». Depuis le conteneur `ui`, `http://localhost:8000` pointe donc vers `ui` lui-même, où aucune API n'écoute : la connexion est refusée. Dans mon navigateur, `http://localhost:8000` marche parce que Docker publie le port 8000 de l'API sur mon PC (`-p 8000:8000`) : `localhost` désigne alors le PC. Entre conteneurs, Compose les met sur un même réseau où chaque service se joint par son nom : `http://api:8000` atteint le conteneur `api`.


Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
 38 passed, 6 warnings in 40.46s
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Le modèle n'est pas dans l'image : il arrive au lancement par un volume en lecture seule, car il change sans nouveau code alors que l'image porte seulement le code et les bibliothèques. Le `.dockerignore` laisse dehors les données, le modèle, le secret `.env`, MLflow, DVC et les tests, pour garder une image légère (1,13 Go), un cache efficace et aucun secret dedans.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.

   **Dans l'image** (`docker build`) : Linux et Python 3.11 (`FROM python:3.11-slim`), les bibliothèques aux versions figées (`requirements-docker.txt`), le code `maintai/` et `ui/` (`COPY`).
   **Au lancement** (`docker run` ou `compose.yaml`) : le modèle (`models/`, par un volume `-v ./models:/app/models:ro`), les données (`data/`, par un volume), la clé API (`.env`, par `--env-file`).

2. Pourquoi la clé API n'est-elle jamais dans l'image ?

   Une image peut être partagée, copiée ou publiée, et toute personne qui la possède peut lire ses couches, donc le secret. Avec `--env-file .env`, la clé est donnée au lancement et reste sur mon PC. Le `.dockerignore` exclut aussi `.env` pour qu'un `COPY` ne l'embarque pas. On peut aussi changer la clé sans reconstruire l'image.

3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?

   Au TP4, le wheel livre le code, sans le modèle. Au TP5, MLflow et DVC suivent les expériences, les modèles et les données. Docker ajoute l'**environnement d'exécution** : le système, la version de Python et les bibliothèques figées (`scikit-learn==1.8.0`) sont emballés avec le code. L'API tourne donc de la même façon sur n'importe quel PC avec Docker ou sur un serveur, sans `.venv` à préparer.

## 8. Le rendu Git

- Lien de la pull request : …
- Le tag `tp6` existe sur GitHub : oui 
- `git status` avant le commit : `.env`, `models/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

…
