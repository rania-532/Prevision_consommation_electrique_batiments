# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** MaintAI  ·  **Membres :** Équipe MaintAI  ·  **Date :** 21/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Installation dans l'environnement virtuel `.venv` :
- `pip install -e .` (version initiale `0.7.0`)
- `python -m maintai.dataset` → `5000 relevés écrits dans data\sensors.csv (taux de panne : 13.6%)`
- `python -m maintai.train` → modèle sauvegardé dans `models\model.joblib` (`accuracy: 0.904`, `recall: 0.75`, `precision: 0.622`, `threshold: 0.3`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
27 failed, 106 passed, 6 warnings in 51.28s
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Il sera **plus bas** que 0,3 : une panne ratée coûte 6,67 fois plus cher qu'une fausse alerte (10 000 DH contre 1 500 DH). Il est donc rentable de déclencher une alerte dès que la probabilité estimée de panne dépasse environ `1500 / (10000 + 1500) ≈ 0,130`, même si cela génère davantage de fausses alertes.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1
        elif alerte and y == 0:
            fp += 1
        elif not alerte and y == 1:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if (vp + fn) > 0 else 0.0
    precision = vp / (vp + fp) if (vp + fp) > 0 else 0.0
    f1 = (2 * rappel * precision / (rappel + precision)) if (rappel + precision) > 0 else 0.0
    return {
        "rappel": round(rappel, 3),
        "precision": round(precision, 3),
        "f1": round(f1, 3),
    }


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    return cout_alerte / (cout_panne + cout_alerte)
```

Sortie de `python -m maintai.evaluation` :

```
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Parce que le score F1 est la moyenne harmonique du rappel et de la précision : il traite les faux négatifs et les faux positifs de façon symétrique, comme s'ils coûtaient le même prix. Or, dans l'atelier, une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH ; le seuil du meilleur F1 (0,35) laisse passer 38 pannes (contre 17 à 0,15) et coûte 459 500 DH, soit 111 000 DH de plus.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

Oui, l'ordre est identique pour les deux méthodes : `vibration_mm_s` (2,164 / 0,519) > `temperature_c` (1,370 / 0,171) > `load_pct` (1,248 / 0,162) > `runtime_hours` (0,718 / 0,055).
Cet ordre correspond exactement à `maintai/dataset.py` où, multiplié par l'écart-type de chaque variable, `0.6 × std(vibration)` domine nettement, suivi de `0.08 × 10 = 0.8` pour la température, `0.03 × 23.1 ≈ 0.69` pour la charge et `0.00008 × 5774 ≈ 0.46` pour les heures de fonctionnement.

Relation entre `base`, `contributions` et `logit` : pour une régression logistique sur variables standardisées, `base` est l'intercept (`-3.728`), chaque contribution est `coef × z` (où `z` est la valeur standardisée), et `base + somme(contributions) = logit` (`-3.728 + 3.125 + 1.733 + 1.313 + 0.619 = +3.062`), dont la sigmoïde `1 / (1 + e^(-3.062)) = 0.9553` redonne exactement la probabilité de `/v1/predict`.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    coefs = model.named_steps["clf"].coef_[0]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, coefs)}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    clf = model.named_steps["clf"]
    coefs = clf.coef_[0]
    brut = {f: float(c * v) for f, c, v in zip(FEATURES, coefs, z)}
    contribs = {
        f: round(v, 3)
        for f, v in sorted(brut.items(), key=lambda kv: abs(kv[1]), reverse=True)
    }
    base = float(clf.intercept_[0])
    logit = base + sum(brut.values())
    proba = 1.0 / (1.0 + math.exp(-logit))
    return {
        "base": round(base, 3),
        "contributions": contribs,
        "logit": round(logit, 3),
        "probabilite": round(proba, 4),
    }
```

```python
@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    res = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(
        probabilite=res["probabilite"],
        base=res["base"],
        contributions=res["contributions"],
    )
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```json
Requête POST /v1/explain :
{"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}

Réponse 200 :
{
  "probabilite": 0.9553,
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 3.125,
    "temperature_c": 1.733,
    "load_pct": 1.313,
    "runtime_hours": 0.619
  }
}
```

« Alerte à 95,5 % de risque de panne sur cette machine : c'est avant tout la vibration élevée (6,1 mm/s) et, dans une moindre mesure, la température (72,5 °C) qui font monter le score — il faut inspecter les paliers et le refroidissement en priorité. »

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    hausse = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, hausse) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    tres_usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, tres_usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py`, `test_monitoring.py` |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_tracking.py`, `test_evaluation.py`, `test_explain.py`, `test_comportement.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_assistant_api.py`, `test_explain_api.py` |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_ui.py`, `test_cli.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : **oui** (`Version : 1.0.0`, `Seuil utilisé : 0,15`).

Résultat final de `ruff check maintai tests ui` et `python -m pytest` après réinstallation en mode éditable (`pip install -e .`) :
- `ruff check maintai tests ui` : `All checks passed!`
- `python -m pytest` : `133 passed, 6 warnings in 47.19s`

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

Non exécuté localement : ce dossier `maintai-starter-tp10` n'est pas encore initialisé dans un dépôt Git avec un remote GitHub. Les commandes exactes pour le dépôt Git, la PR et le tag `v1.0.0` sont fournies dans `COMMANDS_TP10.txt`.

## 5. Décision : l'ADR 009 « le seuil par le coût »

`docs/adr/009-seuil-par-le-cout.md` créé à partir de `docs/adr/000-modele.md` :
- Coûts retenus : 10 000 DH par panne ratée (`FN`), 1 500 DH par fausse alerte (`FP`).
- Seuil choisi : `0,15` (coût total de `348 500 DH` sur 1 000 relevés, proche du seuil théorique `0,130`).
- Impact atelier : 238 alertes pour 1 000 relevés (`119 VP + 119 FP`, précision `0,500`), et 17 pannes encore ratées (`FN`) au lieu de 34 avec l'ancien seuil `0,30` (rappel `0,875`).

## 6. Questions de compréhension

1. **Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**
   Non. À cause du déséquilibre des classes (86,4 % de machines saines, 13,6 % de pannes), l'exactitude est trompeuse : la baseline « jamais de panne » a un rappel de 0,000 (elle rate 100 % des pannes), alors que MaintAI au seuil 0,15 a un rappel de 0,875 (119 pannes sur 136 détectées).
2. **Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**
   Au seuil 0,50, le rappel tombe à 0,574 : 58 pannes sur 136 sont ratées, ce qui coûte **622 000 DH** pour 1 000 relevés, contre **348 500 DH** au seuil 0,15 (+273 500 DH de surcoût).
3. **Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?**
   La régression logistique est linéaire sur l'échelle du logit (`base + somme(coef_i * z_i)`), donc chaque variable contribue indépendamment et additivement. Une forêt aléatoire combine des arbres de décision avec des seuils non linéaires et des interactions entre variables : il n'existe ni intercept ni somme pondérée linéaire ; il faut utiliser TreeSHAP ou des méthodes d'approximation.
4. **Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**
   Les tests unitaires vérifient la mécanique du code (types, formes, API), tandis que les tests de comportement vérifient les propriétés du modèle entraîné (qualité minimale au seuil choisi, sens de variation, alerte sur machine très usée). Si le jeu de données a changé, s'il y a eu une dérive, un mauvais seuil dans `config.py` ou un sur-apprentissage / inversion de signe, le modèle ne respecte plus le contrat métier même si le code est valide.

## 7. Le rendu Git

Travail effectué dans `C:\Users\joy\Desktop\maintai-starter-tp10` (dossier starter autonome sans `.git` ni dépôt parent `TP/`). La création de la branche `tp10`, le commit, le push, la pull request `tp10` → `main` et le tag `v1.0.0` sont à exécuter dans le dépôt Git du groupe selon `COMMANDS_TP10.txt`.

## 8. Ce qui reste flou

Aucun point technique bloquant sur les sprints 1, 2 et 3 ; seule la livraison Git/CI (`tp10` → `main`, `v1.0.0`, publication `ghcr.io`) reste à exécuter dans le dépôt GitHub du groupe.
