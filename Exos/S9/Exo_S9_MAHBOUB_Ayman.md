# Exercices S9 : CI, dérive et version déployée

**Groupe :** G2  ·  **Membre :** Ayman Mahboub  ·  **Date :** 24/12/2026

Travail fait sur une copie de mon TP7 (`TPs/TP7/tp7_ayman_mahboub`), sans modifier le `ci.yml` du groupe.

---

## Exercice 1 : la CI en panne

**Prédictions (avant d'exécuter) :** non faites avant l'exécution.

J'ai introduit une seule erreur à la fois dans `ci.yml`, puis lancé `python -m pytest tests/test_ci.py`. Sans erreur : `6 passed`.

| Variante | Résultat | Test qui échoue | Message |
|---|---|---|---|
| 1. `TPs/tP7/...` au lieu de `TPs/TP7/...` | 1 failed, 5 passed | `test_workflow_works_in_the_project_folder` | `'TPs/tP7/tp7_ayman_mahboub' == 'TPs/TP7/tp7_ayman_mahboub'` |
| 2. `needs: test` supprimé | 1 failed, 5 passed | `test_image_is_built_only_after_green_tests` | `KeyError: 'needs'` |
| 3. `refs/heads/v` au lieu de `refs/tags/v` | 1 failed, 5 passed | `test_image_is_published_only_for_version_tags_without_a_written_password` | `assert 'refs/tags/v' in "startsWith(github.ref, 'refs/heads/v')"` |
| 4. Une tabulation dans l'indentation | 5 failed, 1 passed | tous ceux qui lisent `ci.yml` | `found character '\t' that cannot start any token` |

**Ce qui se passerait sur GitHub :**

1. Windows ne distingue pas `tP7` et `TP7`, mais Linux oui. Le dossier n'existe pas sur la machine de GitHub : le job échoue dès la première commande.
2. Les jobs `test` et `image` partent en même temps. L'image se construit même si les tests échouent.
3. Un tag `v0.5.1` donne `refs/tags/v0.5.1` : la condition est fausse et l'étape de publication est sautée, sans erreur.
4. Le fichier est illisible, donc aucun job ne démarre. Le seul test qui passe lit `deploy/compose.yaml`.

**Lesquelles passent inaperçues dans une pull request ?** Sans `test_ci.py`, les variantes 2 et 3 : tout reste vert. La 2 est la plus dangereuse, car un tag peut publier une image dont les tests ont échoué. Avec la 3, il manque seulement l'image, et on s'en aperçoit au déploiement.

---

## Exercice 2 : combien de relevés chauds pour l'alarme ?

### (a) Par le calcul

L'alarme sonne quand la moyenne reçue s'écarte de plus de 0,5 écart-type de celle de l'entraînement (59,8 °C, écart-type 10,0 °C). Avec 50 relevés normaux et `k` relevés plus chauds de 15 °C :

```
écart = (15 × k / (50 + k)) / 10 = 1,5 k / (50 + k)
écart > 0,5   <=>   1,5 k > 25 + 0,5 k   <=>   k > 25
```

Il faut donc **26 relevés chauds**.

### (b) Par la mesure

Journal vidé avant chaque essai, puis 50 relevés normaux (`--seed 1`) et `k` relevés chauds (`--hotter 15 --seed 2`) :

| k | Écart calculé | Écart mesuré | Résultat |
|---|---|---|---|
| 25 | 0,500 | 0,49 | pas de dérive |
| 26 | 0,513 | 0,52 | **DÉRIVE** |
| 27 | 0,526 | 0,56 | **DÉRIVE** |

### (c) Pourquoi un écart entre le calcul et la mesure ?

Le calcul suppose des moyennes parfaites. Or les 50 relevés normaux ont une moyenne de 59,6 °C et les 26 relevés chauds de 75,2 °C, au lieu de 59,8 et 74,8 °C.

L'accord avec 26 tient en partie à la graine choisie. J'ai refait le tirage 200 fois, en ajoutant les relevés chauds un par un jusqu'à la première alarme : elle arrive entre 4 et 46 relevés, avec une médiane de 22. La médiane est sous 26 car l'écart varie à chaque relevé : il peut dépasser 0,5 un instant par hasard.

**Avec 500 relevés normaux :** 1,5 k / (500 + k) > 0,5 donne k > 250, soit **251 relevés chauds**. Plus le journal est long, plus l'alarme est lente.

---

## Exercice 3 : une fenêtre récente

### L'option `--last`

```python
p.add_argument("--last", type=int, default=None, help="ne juger que les N derniers relevés")
args = p.parse_args(argv or [])
if args.last is not None and args.last < MIN_ROWS:
    p.error(f"--last doit valoir au moins {MIN_ROWS}")
...
current = load_predictions(settings.predictions_log)
if args.last is not None:
    current = current.tail(args.last)      # le journal est écrit dans l'ordre d'arrivée
```

Une fenêtre de moins de 30 relevés est refusée : sinon `drift` répondrait toujours « il en faut au moins 30 » avec le code 0, comme si tout allait bien.

Trois tests ajoutés, tous verts : le journal entier cache la dérive, `--last 40` la montre, `--last 10` est refusé.

### Mesures

Journal : 200 relevés normaux, puis 40 relevés plus chauds de 15 °C.

| Fenêtre | Relevés chauds | Température | Vibration | Charge | Heures | Code de sortie |
|---|---|---|---|---|---|---|
| tout (240) | 40 | 0,21 | 0,02 | 0,10 | 0,04 | 0, pas de dérive |
| `--last 100` | 40 | 0,59 | 0,00 | 0,16 | 0,07 | 1, **DÉRIVE** |
| `--last 50` | 40 | 1,19 | 0,15 | 0,17 | 0,13 | 1, **DÉRIVE** |
| `--last 40` | 40 | 1,52 | 0,03 | 0,12 | 0,09 | 1, **DÉRIVE** |
| `--last 30` | 30 | 1,53 | 0,07 | 0,05 | 0,09 | 1, **DÉRIVE** |

Le journal entier dilue les 40 relevés chauds dans 200 relevés normaux et ne voit rien.

### Quelle fenêtre pour un relevé par minute ?

Pour une fenêtre de N relevés et une hausse de 15 °C, il faut plus de N / 3 relevés chauds. J'ai aussi compté les fausses alarmes sur la température, avec 2 000 tirages de relevés normaux :

| Fenêtre | Délai avant l'alarme | Fausses alarmes |
|---|---|---|
| 30 | environ 11 min | 1 % |
| 50 | environ 17 min | 0,1 % |
| 100 | environ 34 min | 0 sur 2 000 |

Je choisis **50** : six minutes de plus que 30, mais dix fois moins de fausses alarmes. À 1 %, une vérification par minute donnerait plusieurs fausses alarmes par jour, et l'atelier finirait par les ignorer.

---

## Exercice 4 : quelle version tourne ?

### Le champ `version` dans `/health`

- `maintai/__init__.py` : `__version__ = "0.5.2"`
- `maintai/api/schemas.py` : `version: str` ajouté à `HealthOut`
- `maintai/api/main.py` : `HealthOut(..., version=__version__)`
- `tests/test_api.py` : `version` ajouté à la réponse attendue

La version vient de `__version__` : elle n'est écrite qu'à un seul endroit.

### (a) Quel test échoue ?

`test_health`, car il compare la réponse entière :

```
AssertionError: assert {'model_loade...ion': '0.5.2'} == {'model_loade...status': 'ok'}
  Left contains 1 more item:
  {'version': '0.5.2'}
```

Après correction, 52 tests passent sur 53. Le dernier, `test_package.py`, compare le code à la version installée sur mon PC (0.7.0, celle du TP9) ; il demande de relancer `pip install -e .`.

### (b) Déploiement et retour arrière

Les deux images ont été **construites sur mon PC** (`maintai-exo`), pas publiées sur ghcr.io, pour ne pas créer de tag dans le dépôt du groupe. J'ai utilisé `deploy/compose.yaml` en changeant seulement `MAINTAI_IMAGE` dans `.env`, puis `docker compose up -d` :

| Étape | Image (api et ui) | Réponse de `/health` |
|---|---|---|
| 1. Avant | `v0.5.0` | `{"status":"ok","model_loaded":true}` |
| 2. Déploiement | `v0.5.2` | `{"status":"ok","model_loaded":true,"version":"0.5.2"}` |
| 3. Retour arrière | `v0.5.0` | `{"status":"ok","model_loaded":true}` |

Après le retour arrière, `version` disparaît : l'ancienne image contient l'ancien code. L'absence du champ indique donc une version antérieure à 0.5.2.

### (c) Changer le test ou renoncer au champ ?

Changer le test. Ajouter un champ ne gêne pas un client qui lit `status` ou `model_loaded` ; c'est le test qui était trop strict.

Renommer `status` serait différent : tout client qui lit ce champ casserait. Dans MaintAI, `client.py` (TP3) renvoie la réponse de `/health` telle quelle, et ni l'interface ni la page web n'y lisent `status`. Le risque vient surtout des outils extérieurs, comme un script de surveillance. Il faudrait garder l'ancien nom un certain temps à côté du nouveau.

---

## Conclusion

- **Une CI verte ne prouve pas tout.** Sans `needs: test`, ou avec une mauvaise condition de tag, rien ne devient rouge dans une pull request. Il faut donc aussi tester le fichier `ci.yml`.
- **Une dérive récente se perd dans un long journal.** Sur 240 relevés, l'écart de température est de 0,21 et rien n'est signalé ; sur les 50 derniers, il est de 1,19 et l'alarme sonne.
- **Un seul essai ne suffit pas pour conclure.** Le calcul donne 26 relevés chauds, mais l'alarme est arrivée entre 4 et 46 selon le tirage.
- **Une API doit dire quelle version tourne.** Le champ `version` a permis de vérifier le déploiement, puis le retour arrière, sans casser les clients existants.
