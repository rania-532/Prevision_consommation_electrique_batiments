## Exercice 1 — La CI en panne

### Variante 1 — Chemin du projet incorrect

**A. Prédiction :** Le test vérifiant le chemin du projet devrait échouer à cause d'une différence dans le nom du répertoire.

**B. Résultat :** `1 failed, 5 passed`.

Test échoué : `test_workflow_works_in_the_project_folder`.

```text
AssertionError: assert 'TP/tP7_BIKIKRE_RANIA' == 'TP/TP7_BIKIKRE_RANIA'
```

**C. Explication :** La casse du chemin est incorrecte (`tP7` au lieu de `TP7`). Le runner Linux de GitHub Actions distingue les majuscules et les minuscules : les commandes risquent donc de ne pas trouver le répertoire.

### Variante 2 — Dépendance entre les jobs absente

**A. Prédiction :** Le test vérifiant que la construction de l'image dépend de la réussite des tests devrait échouer.

**B. Résultat :** `1 failed, 5 passed`.

Test échoué : `test_image_is_built_only_after_green_tests`.

```text
KeyError: 'needs'
```

**C. Explication :** Le job `image` ne contient pas `needs: test`. Il peut donc s'exécuter indépendamment du job `test`, et potentiellement publier une image même si les tests échouent.

### Variante 3 — Condition de publication incorrecte

**A. Prédiction :** Le test vérifiant la publication uniquement lors d'un tag de version devrait échouer.

**B. Résultat :** `1 failed, 5 passed`.

Test échoué : `test_image_is_published_only_for_version_tags_without_a_written_password`.

```text
assert 'refs/tags/v' in "startsWith(github.ref, 'refs/heads/v')"
```

**C. Explication :** La condition utilise `refs/heads/v` au lieu de `refs/tags/v`. Lorsqu'un tag de version est poussé, l'étape de publication est ignorée. Le workflow peut être vert sans que l'image soit publiée sur GHCR.

### Variante 4 — Tabulation interdite en YAML

**A. Prédiction :** Le chargement du workflow devrait échouer à cause de la tabulation.

**B. Résultat :** `5 failed, 1 passed`.

```text
yaml.scanner.ScannerError:
found character '\t' that cannot start any token
line 33, column 1
```

**C. Explication :** YAML n'autorise pas les tabulations pour l'indentation. Le fichier ne peut donc pas être analysé. Les cinq tests qui chargent le workflow échouent, tandis que le test portant uniquement sur `compose.yaml` réussit.

### Conclusion — Question (c)

Les variantes 2 et 3 peuvent passer inaperçues dans une PR : les vérifications habituelles peuvent être vertes alors que la dépendance entre les jobs est absente (variante 2) ou que la publication ne se déclenchera pas lors d'un tag (variante 3).

La variante 2 est la plus dangereuse : elle peut permettre de publier une image sans attendre la réussite des tests. La variante 3 empêche surtout la publication attendue.

### Exercice 2 — Combien de relevés chauds pour l'alarme ?

**Objectif :** déterminer combien de relevés dont la température est augmentée de 15 °C sont nécessaires pour déclencher une alarme de dérive.

#### (a) Calcul théorique

Données d'entraînement :
- Moyenne : 59,8 °C
- Écart-type : 10 °C
- Nombre de relevés normaux : 50
- Augmentation des relevés chauds : 15 °C

L'écart normalisé théorique en fonction du nombre \(k\) de relevés chauds est :

\[
E(k)=\frac{1,5k}{50+k}
\]

Le seuil de dérive étant de 0,5 :

\[
\frac{1,5k}{50+k}>0,5
\Longrightarrow k>25
\]

Le minimum théorique est donc **26 relevés chauds**.

#### (b) Vérification expérimentale

Après avoir vidé le journal `logs/predictions.jsonl`, on envoie 50 relevés normaux :

```powershell
python -m maintai.simulate --n 50 --url http://localhost:8000 --key "allo"
```

Résultat :

```text
50 relevés envoyés à http://localhost:8000 : 10 alertes
```

**Premier essai : 26 relevés chauds**

```powershell
python -m maintai.simulate --n 26 --hotter 15 --seed 2 --url http://localhost:8000 --key "allo"
python -m maintai.drift
```

Résultat :

```text
26 relevés envoyés à http://localhost:8000 : 7 alertes

76 relevés reçus, comparés à 5000 relevés d'entraînement
temperature_c    écart  0.52   DÉRIVE
Dérive sur : temperature_c.
```

**Deuxième essai : 25 relevés chauds**
On vide à nouveau le journal, puis les 50 relevés normaux avant d'ajouter 25 relevés chauds.

```powershell
Clear-Content .\logs\predictions.jsonl
python -m maintai.simulate --n 50 --url http://localhost:8000 --key "allo"
python -m maintai.simulate --n 25 --hotter 15 --seed 2 --url http://localhost:8000 --key "allo"
python -m maintai.drift
```

Résultat :

```text
25 relevés envoyés à http://localhost:8000 : 12 alertes

75 relevés reçus, comparés à 5000 relevés d'entraînement
temperature_c    écart  0.49   ok
Pas de dérive.
```

Les résultats confirment que 26 relevés chauds sont nécessaires pour déclencher la dérive dans cette expérience, alors que 25 ne suffisent pas.

#### (c) Écart entre la formule et la mesure

La formule théorique suppose que la moyenne des relevés normaux est exactement égale à 59,8 °C et que l'augmentation moyenne des relevés chauds est exactement de 15 °C. En pratique, les valeurs générées présentent des variations aléatoires.

Cela explique la légère différence entre les valeurs théoriques et mesurées :
- Pour 26 relevés : 0,513 théorique contre 0,52 mesuré.
- Pour 25 relevés : 0,500 théorique contre 0,49 mesuré.

**Cas de 500 relevés normaux :**

\[
E(k)=\frac{1,5k}{500+k}
\]

Pour dépasser le seuil de 0,5, il faut \(k>250\). Il faudrait donc théoriquement **251 relevés chauds**.

**Conclusion :** plus le nombre de relevés normaux est important, plus il faut ajouter de relevés chauds pour détecter une dérive. Un volume important de données habituelles peut donc masquer l'effet d'un changement dans les nouvelles données.

## Exercice 3 — Une fenêtre récente

### 1. Préparation des données

Le journal est vidé, puis on envoie 200 relevés normaux suivis de 40 relevés chauds, dont la température est augmentée de 15 °C.

```powershell
Clear-Content .\logs\predictions.jsonl

python -m maintai.simulate --n 200 --url http://localhost:8000 --key "allo"

python -m maintai.simulate --n 40 --hotter 15 --seed 2 --url http://localhost:8000 --key "allo"
```

### 2. Vérification de l'option `--last`

**Sans option :**

```text
240 relevés reçus, comparés à 5000 relevés d'entraînement
temperature_c    écart  0.21   ok
vibration_mm_s   écart  0.02   ok
load_pct         écart  0.10   ok
runtime_hours    écart  0.04   ok
Pas de dérive.
Code de sortie : 0
```

**Avec `--last 40` :**

```text
40 relevés reçus, comparés à 5000 relevés d'entraînement
temperature_c    écart  1.52   DÉRIVE
vibration_mm_s   écart  0.03   ok
load_pct         écart  0.12   ok
runtime_hours    écart  0.09   ok
Dérive sur : temperature_c.
Code de sortie : 1
```

L'option `--last 40` sélectionne uniquement les 40 derniers relevés. La dérive de température est détectée, contrairement à l'analyse de tout le journal.

### 3. Classement et mesure des écarts

Les fenêtres sont classées de la plus grande à la plus petite :

- Tout le journal : 240 relevés (200 normaux + 40 chauds).
- `--last 100` : 60 normaux + 40 chauds.
- `--last 50` : 10 normaux + 40 chauds.
- `--last 30` : 30 relevés chauds uniquement.

**Résultats mesurés :**

| Fenêtre | Température | Vibration | Charge | Durée | Détection |
|---|---:|---:|---:|---:|---|
| Tout le journal (240) | 0.21 | 0.02 | 0.10 | 0.04 | Aucune |
| `--last 100` | 0.59 | 0.00 | 0.16 | 0.07 | Température |
| `--last 50` | 1.19 | 0.15 | 0.17 | 0.13 | Température |
| `--last 40` | 1.52 | 0.03 | 0.12 | 0.09 | Température |
| `--last 30` | 1.53 | 0.07 | 0.05 | 0.09 | Température |

On observe que plus la fenêtre se concentre sur les relevés récents, plus l'écart de température augmente. Le seuil de détection est de 0.5 écart-type.

### 4. Choix de la fenêtre

Pour une machine qui envoie un relevé par minute, je choisirais une fenêtre de 50 relevés, soit environ 50 minutes.

Une petite fenêtre permet de détecter rapidement les changements récents, mais elle est plus sensible aux variations ponctuelles.

Une grande fenêtre fournit une moyenne plus stable, mais peut retarder la détection d'une dérive récente.


# Exercice 4 — Quelle version tourne ?

## 1. Modification de l'API

L'objectif est d'ajouter un champ `version` à la réponse de `GET /health`, afin de connaître la version de MaintAI réellement exécutée par le conteneur.

Trois modifications ont été effectuées :

- Dans `maintai/__init__.py`, la version du package a été mise à jour à `0.5.2`.
- Dans `maintai/api/schemas.py`, le champ `version: str` a été ajouté au modèle `HealthOut`.
- Dans `maintai/api/main.py`, la fonction `health()` renvoie désormais `version=__version__`.

Le test `test_health` dans `tests/test_api.py` a également été adapté pour vérifier la présence du nouveau champ.

## 2. Publication de la version v0.5.2

Après installation du package en mode éditable et exécution des tests :

```text
50 passed, 6 warnings in 35.16s
```

Le commit contenant les quatre fichiers modifiés a été créé, puis le tag Git `v0.5.2` a été poussé sur GitHub.

Les deux vérifications GitHub Actions ont réussi. Le workflow a construit et publié l'image :

```text
ghcr.io/rania-532/maintai:v0.5.2
```

## 3. Déploiement et retour arrière

### a. Avant le déploiement : v0.5.0

La requête :

```powershell
Invoke-RestMethod http://localhost:8000/health | ConvertTo-Json
```

a retourné :

```json
{
    "status": "ok",
    "model_loaded": true
}
```

La commande `docker compose ps` a confirmé que les deux services utilisaient l'image `ghcr.io/rania-532/maintai:v0.5.0` :

| Service | Image | État |
|---|---|---|
| API | maintai:v0.5.0 | Up |
| UI | maintai:v0.5.0 | Up |

Le champ `version` était absent de la réponse.

### b. Après le déploiement : v0.5.2

L'image `v0.5.2` a été récupérée depuis GHCR, puis les conteneurs ont été recréés avec Docker Compose.

Pour sélectionner cette image :

```powershell
$env:MAINTAI_IMAGE = "ghcr.io/rania-532/maintai:v0.5.2"
docker compose pull
docker compose up -d
```

La réponse de `/health` est devenue :

```json
{
    "status": "ok",
    "model_loaded": true,
    "version": "0.5.2"
}
```

La commande `docker compose ps` a confirmé :

| Service | Image | État |
|---|---|---|
| API | maintai:v0.5.2 | Up |
| UI | maintai:v0.5.2 | Up |

Le nouveau champ permet donc de connaître directement la version de l'API en cours d'exécution.

### c. Après le retour arrière : v0.5.0

Pour revenir à l'ancienne version :

```powershell
$env:MAINTAI_IMAGE = "ghcr.io/rania-532/maintai:v0.5.0"
docker compose pull
docker compose up -d
```

Après le redémarrage des conteneurs, la requête `/health` a retourné :

```json
{
    "status": "ok",
    "model_loaded": true
}
```

La commande `docker compose ps` a confirmé que les deux services utilisaient de nouveau `ghcr.io/rania-532/maintai:v0.5.0` et étaient en état `Up`.

Le champ `version` a disparu, car l'image `v0.5.0` contient l'ancienne implémentation de l'API, qui ne connaissait pas encore ce champ.

### d. Comparaison des trois états

| Élément | Avant | Après déploiement | Après retour arrière |
|---|---|---|---|
| Version Docker | v0.5.0 | v0.5.2 | v0.5.0 |
| API | Up | Up | Up |
| UI | Up | Up | Up |
| status | ok | ok | ok |
| model_loaded | true | true | true |
| version | Absent | 0.5.2 | Absent |

## 4. Réponses aux questions

### (a) Quel test existant va échouer, et pourquoi ? Que répondra `/health` après le retour arrière ?

Le test concerné est `test_health` dans `tests/test_api.py`.

Avant la modification, il vérifiait exactement deux champs :

```python
assert r.json() == {
    "status": "ok",
    "model_loaded": True
}
```

Après l'ajout du champ `version`, cette assertion échoue, car la réponse JSON contient une propriété supplémentaire. Il faut donc adapter le test pour prendre en compte le nouveau contrat de l'API.

Après le retour à `v0.5.0`, `/health` répond de nouveau avec :

```json
{
    "status": "ok",
    "model_loaded": true
}
```

Le champ `version` est absent puisque le conteneur exécute l'ancienne image Docker.

### (b) Déploiement et retour arrière

Le déploiement de `v0.5.2` et le retour à `v0.5.0` ont été réalisés avec Docker Compose.

Les vérifications de `/health` et `docker compose ps` ont confirmé le changement effectif des images utilisées par les deux conteneurs.

### (c) Fallait-il changer le test ou renoncer au champ ? Quel client serait cassé si `status` était renommé ?

Il fallait modifier le test plutôt que renoncer au champ `version`.

Le nouveau champ enrichit la réponse de l'API sans supprimer les propriétés existantes. Le test doit donc évoluer avec le contrat de réponse.

En revanche, renommer `status` aurait pu casser les clients qui utilisent déjà cette propriété pour vérifier l'état de l'API.

Le client TP3 est ici considéré comme le client potentiellement concerné, sous réserve de vérifier son utilisation effective de `status`. Il ne faut pas renommer une propriété existante sans vérifier les dépendances des clients.

## 5. Conclusion

Cet exercice montre qu'une version déclarée dans le code n'est pas nécessairement la version réellement exécutée par un conteneur.

Le champ `version` permet de distinguer les versions déployées, tandis que Docker Compose permet de réaliser un retour arrière vers une image précédente.

Le rollback vers `v0.5.0` a également montré qu'une ancienne image conserve son ancien contrat d'API : le champ `version` n'y apparaît donc pas.

La compatibilité avec les clients existants doit être préservée lorsqu'on fait évoluer une API.