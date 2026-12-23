# Compte rendu reformulé des exercices

## Exercice 1 — Diagnostic d'une CI défaillante

Cet exercice montre que certains défauts d'un workflow GitHub Actions peuvent être difficiles à repérer dans une Pull Request. Les résultats obtenus sont synthétisés ci-dessous.

### 1. Chemin du projet mal écrit

Le test `test_workflow_works_in_the_project_folder` échoue, avec `1 failed, 5 passed` :

```text
AssertionError: assert 'TP/tP7_BIKIKRE_RANIA' == 'TP/TP7_BIKIKRE_RANIA'
```

La différence concerne la casse de `tP7` et `TP7`. Les runners Linux distinguent les majuscules et les minuscules. Le workflow risque donc d'exécuter ses commandes dans un dossier qui n'existe pas.

### 2. Dépendance manquante entre les jobs

Le test `test_image_is_built_only_after_green_tests` échoue avec `1 failed, 5 passed` et l'erreur suivante :

```text
KeyError: 'needs'
```

Le job `image` ne contient pas la dépendance :

```yaml
needs: test
```

Il peut donc commencer avant la fin du job `test`, voire construire une image alors que les tests ont échoué. Cette variante est la plus dangereuse, car elle peut conduire à publier une image non validée.

### 3. Condition de publication incorrecte

Le test `test_image_is_published_only_for_version_tags_without_a_written_password` échoue car le workflow utilise :

```yaml
startsWith(github.ref, 'refs/heads/v')
```

La condition correcte pour déclencher la publication sur les tags de version est :

```yaml
startsWith(github.ref, 'refs/tags/v')
```

Avec `refs/heads/v`, le workflow peut rester vert sans publier l'image lors d'un tag.

### 4. Tabulation interdite dans le YAML

Le chargement du workflow échoue avec `5 failed, 1 passed` :

```text
yaml.scanner.ScannerError:
found character '\t' that cannot start any token
line 33, column 1
```

YAML exige une indentation avec des espaces. Les tabulations empêchent l'analyse du fichier, ce qui explique l'échec des tests qui chargent le workflow. Le test indépendant de `compose.yaml` reste valide.

### Conclusion de l'exercice 1

Les erreurs liées à `needs` et à la condition de publication peuvent passer inaperçues dans une Pull Request. La première compromet la qualité de l'image publiée ; la seconde empêche la publication attendue lors d'un tag.

---

## Exercice 2 — Nombre de relevés chauds nécessaires

### Objectif

On cherche le nombre minimal de relevés dont la température est augmentée de 15 °C pour dépasser le seuil de dérive fixé à 0,5.

### Calcul théorique

Les données sont : moyenne de 59,8 °C, écart-type de 10 °C, 50 relevés normaux et une augmentation de 15 °C pour chaque relevé chaud. Pour `k` relevés chauds :

\[
E(k)=\frac{1,5k}{50+k}
\]

La condition de détection est :

\[
\frac{1,5k}{50+k}>0,5
\quad\Longrightarrow\quad k>25
\]

Il faut donc théoriquement **26 relevés chauds**.

### Vérification expérimentale

Après avoir vidé le journal, 50 relevés normaux sont envoyés :

```powershell
python -m maintai.simulate --n 50 --url http://localhost:8000 --key "allo"
```

Avec 26 relevés chauds :

```powershell
python -m maintai.simulate --n 26 --hotter 15 --seed 2 --url http://localhost:8000 --key "allo"
python -m maintai.drift
```

La sortie indique `temperature_c`, un écart de `0.52` et le statut `DÉRIVE`.

Avec 25 relevés chauds, après réinitialisation du journal :

```powershell
Clear-Content .\logs\predictions.jsonl
python -m maintai.simulate --n 50 --url http://localhost:8000 --key "allo"
python -m maintai.simulate --n 25 --hotter 15 --seed 2 --url http://localhost:8000 --key "allo"
python -m maintai.drift
```

L'écart mesuré est `0.49` et le statut reste `ok`. L'expérience confirme donc que 26 relevés chauds sont nécessaires dans cette simulation.

### Écart entre théorie et mesure

La formule suppose des valeurs exactes, alors que les données simulées comportent une part aléatoire. On observe ainsi 0,513 théorique contre 0,52 mesuré pour 26 relevés, et 0,500 théorique contre 0,49 mesuré pour 25 relevés.

Avec 500 relevés normaux, la formule devient :

\[
E(k)=\frac{1,5k}{500+k}
\]

Le seuil est alors dépassé pour `k > 250`, soit **251 relevés chauds**. Un historique normal plus important peut donc masquer temporairement une dérive récente.

---

## Exercice 3 — Intérêt d'une fenêtre récente

### Préparation

On envoie 200 relevés normaux suivis de 40 relevés chauds :

```powershell
Clear-Content .\logs\predictions.jsonl
python -m maintai.simulate --n 200 --url http://localhost:8000 --key "allo"
python -m maintai.simulate --n 40 --hotter 15 --seed 2 --url http://localhost:8000 --key "allo"
```

### Comparaison des fenêtres

Sans `--last`, les 240 relevés sont analysés ensemble. La température présente un écart de 0,21 : aucune dérive n'est signalée.

Avec `--last 40`, seuls les relevés chauds récents sont considérés : l'écart de température atteint 1,52 et la dérive est détectée.

| Fenêtre | Température | Vibration | Charge | Durée | Diagnostic |
|---|---:|---:|---:|---:|---|
| Journal complet, 240 relevés | 0,21 | 0,02 | 0,10 | 0,04 | Aucune dérive |
| `--last 100` | 0,59 | 0,00 | 0,16 | 0,07 | Température |
| `--last 50` | 1,19 | 0,15 | 0,17 | 0,13 | Température |
| `--last 40` | 1,52 | 0,03 | 0,12 | 0,09 | Température |
| `--last 30` | 1,53 | 0,07 | 0,05 | 0,09 | Température |

Les fenêtres correspondent respectivement à 240, 100, 50, 40 et 30 relevés récents. Plus la fenêtre est courte, plus l'effet des relevés chauds devient visible.

### Choix retenu

Pour une machine produisant un relevé par minute, une fenêtre de 50 relevés, soit environ 50 minutes, constitue un compromis acceptable. Une fenêtre courte accélère la détection mais augmente la sensibilité au bruit ; une fenêtre longue est plus stable mais peut masquer une dérive récente.

---

## Exercice 4 — Vérification de la version déployée

### Évolution de l'API

Le champ `version` a été ajouté à la réponse de `GET /health` :

1. `maintai/__init__.py` définit la version `0.5.2` ;
2. `maintai/api/schemas.py` ajoute `version: str` à `HealthOut` ;
3. `maintai/api/main.py` renvoie `version=__version__` ;
4. `tests/test_api.py` vérifie le nouveau contrat.

Les tests aboutissent à :

```text
50 passed, 6 warnings in 35.16s
```

L'image publiée est :

```text
ghcr.io/rania-532/maintai:v0.5.2
```

### Déploiement de la nouvelle version

Avant le déploiement, l'image `v0.5.0` renvoie :

```json
{
  "status": "ok",
  "model_loaded": true
}
```

Pour déployer `v0.5.2` :

```powershell
$env:MAINTAI_IMAGE = "ghcr.io/rania-532/maintai:v0.5.2"
docker compose pull
docker compose up -d
```

La réponse devient :

```json
{
  "status": "ok",
  "model_loaded": true,
  "version": "0.5.2"
}
```

### Retour arrière

Pour restaurer l'ancienne version :

```powershell
$env:MAINTAI_IMAGE = "ghcr.io/rania-532/maintai:v0.5.0"
docker compose pull
docker compose up -d
```

Après le rollback, le champ `version` disparaît, car l'image `v0.5.0` contient l'ancien contrat d'API.

| Élément | Avant | Après déploiement | Après rollback |
|---|---|---|---|
| Image | v0.5.0 | v0.5.2 | v0.5.0 |
| API | Up | Up | Up |
| UI | Up | Up | Up |
| `status` | ok | ok | ok |
| `model_loaded` | true | true | true |
| `version` | Absente | 0.5.2 | Absente |

### Analyse de compatibilité

Le test `test_health` peut échouer s'il compare strictement l'ancien JSON, car la réponse contient désormais un champ supplémentaire. Il est préférable de mettre à jour le test plutôt que de supprimer `version`.

En revanche, renommer `status` pourrait casser les clients qui utilisent cette propriété pour vérifier la disponibilité de l'API. Le client TP3 est identifié comme client potentiellement concerné, sous réserve de vérifier son utilisation effective.

## Conclusion générale

Les exercices mettent en évidence les bonnes pratiques suivantes :

- respecter exactement la casse des chemins dans une CI Linux ;
- déclarer les dépendances entre jobs avec `needs` ;
- utiliser `refs/tags/v` pour une publication déclenchée par un tag ;
- n'utiliser que des espaces pour indenter du YAML ;
- privilégier une fenêtre récente pour repérer une dérive actuelle ;
- exposer la version de l'application dans un endpoint de santé ;
- conserver la compatibilité des clients lors de l'évolution d'une API ;
- utiliser des images versionnées pour faciliter le déploiement et le rollback.
