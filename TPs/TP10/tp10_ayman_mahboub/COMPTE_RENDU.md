# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G2  ·  **Membres :** Ayman Mahboub  ·  **Date :** 21/12/2026

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code : non relevée.

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

_(à compléter par Ayman)_

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """vp : pannes annoncées, fp : fausses alertes, fn : pannes ratées, vn : machines saines laissées en paix."""
    panne = np.asarray(y_vrai) == 1
    alerte = np.asarray(proba) >= seuil
    return {
        "vp": int(np.sum(panne & alerte)),
        "fp": int(np.sum(~panne & alerte)),
        "fn": int(np.sum(panne & ~alerte)),
        "vn": int(np.sum(~panne & ~alerte)),
    }


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 ; 0 quand le dénominateur est nul."""
    def ratio(a: int, b: int) -> float:
        return round(a / b, 3) if b else 0.0

    return {
        "rappel": ratio(m["vp"], m["vp"] + m["fn"]),
        "precision": ratio(m["vp"], m["vp"] + m["fp"]),
        "f1": ratio(2 * m["vp"], 2 * m["vp"] + m["fp"] + m["fn"]),
    }


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Seules les erreurs sont comptées : pannes ratées et fausses alertes."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le moins cher ; à coût égal, le seuil le plus haut (moins d'alertes pour l'atelier)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Alerter coûte (1-p)·cout_alerte, se taire coûte p·cout_panne : l'égalité donne ce p."""
    return cout_alerte / (cout_alerte + cout_panne)
```

Sortie de `python -m maintai.evaluation` (extrait, seuils 0,05 à 0,50) :

```
seuil   vp   fp   fn   vn  rappel  précision     f1   coût (DH)
 0.05  132  229    4  635   0.971      0.366  0.531      383500
 0.10  125  163   11  701   0.919      0.434  0.590      354500
 0.15  119  119   17  745   0.875      0.500  0.636      348500 <- le moins cher
 0.20  114   96   22  768   0.838      0.543  0.659      364000
 0.25  108   78   28  786   0.794      0.581  0.671      397000
 0.30  102   62   34  802   0.750      0.622  0.680      433000
 0.35   98   53   38  811   0.721      0.649  0.683      459500
 0.40   93   47   43  817   0.684      0.664  0.674      500500
 0.45   87   37   49  827   0.640      0.702  0.669      545500
 0.50   78   28   58  836   0.574      0.736  0.645      622000
Seuil théorique : 0.1304 · meilleur F1 : 0.35
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 donne le même poids aux deux erreurs. Ici, une panne ratée coûte 6,7 fois plus qu'une fausse alerte : il vaut mieux accepter plus de fausses alertes pour rater moins de pannes.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
variable         coefficient  permutation (AUC)
vibration_mm_s         2.164              0.264
temperature_c          1.370              0.065
load_pct               1.248              0.065
runtime_hours          0.718              0.018
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

L'ordre est le même, mais température et charge sont à égalité en permutation (0,065). Il correspond à `dataset.py` si l'on multiplie chaque poids par l'écart-type de sa variable : vibration 0,6 × 2,1 ≈ 1,27 ; température 0,08 × 10 = 0,80 ; charge 0,03 × 23 ≈ 0,69 ; heures 0,00008 × 5 774 ≈ 0,46. Les poids seuls ne suffisent pas, car les unités sont différentes.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict[str, float]:
    """Les coefficients : variables standardisées, donc comparables entre eux."""
    coefs = model.named_steps["clf"].coef_[0]
    return {nom: float(c) for nom, c in zip(FEATURES, coefs, strict=True)}


def contributions(model, releve: dict) -> dict:
    """Décompose le logit d'un relevé : base (machine moyenne) + une contribution par variable."""
    X = pd.DataFrame([releve])[FEATURES]
    clf = model.named_steps["clf"]
    parts = clf.coef_[0] * model.named_steps["scale"].transform(X)[0]
    base = float(clf.intercept_[0])
    logit = base + float(parts.sum())
    triees = sorted(zip(FEATURES, parts, strict=True), key=lambda c: abs(c[1]), reverse=True)
    return {
        "probabilite": round(float(1 / (1 + np.exp(-logit))), 4),
        "logit": round(logit, 4),
        "base": round(base, 4),
        "contributions": {nom: round(float(v), 4) for nom, v in triees},
    }
```

```python
@router.post("/explain")
def explain(reading: SensorReading) -> dict:
    """La même probabilité que /predict, avec la part de chaque variable (TP10)."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    return contributions(predictor.model, reading.model_dump())
```

Un relevé de votre choix envoyé à `/v1/explain`, et ce que vous diriez au chef d'équipe en une phrase :

```
{"temperature_c": 78, "vibration_mm_s": 4.2, "load_pct": 90, "runtime_hours": 16000}

{"probabilite": 0.9075, "logit": 2.284, "base": -3.7283,
 "contributions": {"temperature_c": 2.4873, "load_pct": 1.5798, "vibration_mm_s": 1.2025, "runtime_hours": 0.7426}}
```

« Le modèle estime le risque de panne à 91 %, surtout à cause de la température, puis de la charge : contrôlez cette machine en priorité. »

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

- **Qualité minimale :** rappel d'au moins 0,80 et précision d'au moins 0,40 au seuil choisi ; ce seuil coûte moins cher que 0,30.
- **Direction :** le risque monte quand une seule des quatre variables augmente.
- **Invariance :** l'ordre des champs ne change pas la probabilité.
- **Cas évidents :** une machine saine ne déclenche pas d'alerte, une machine très usée en déclenche une.

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| Unitaire (une fonction) | `test_data.py`, `test_evaluation.py`, `test_explain.py`, `test_monitoring.py`, `test_client.py` |
| Intégration (API, commande, interface, suivi) | `test_api.py`, `test_assistant_api.py`, `test_explain_api.py`, `test_security.py`, `test_cli.py`, `test_ui.py`, `test_tracking.py`, `test_train.py` |
| RAG et LLM (avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py` |
| Comportement du modèle | `test_comportement.py`, `test_explain.py` |
| Livraison (package, image, CI, fiche) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

## 5. Décision : l'ADR 009 « le seuil par le coût »

Seuil 0,15 : 84 500 DH de moins que 0,30 sur les 1 000 relevés de test. Une validation croisée sur les données d'entraînement donne le même seuil. Voir `docs/adr/009-seuil-par-le-cout.md`.

## 6. Questions de compréhension

1. **Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**

   Non. Cette méthode rate les 136 pannes et coûte 1 360 000 DH ; le modèle en annonce 119 et coûte 348 500 DH. L'exactitude est trompeuse quand 86 % des machines sont saines.

2. **Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**

   À 0,5, on rate 58 pannes au lieu de 17, et le coût passe de 348 500 à 622 000 DH. 0,5 ne serait le bon choix que si les deux erreurs coûtaient le même prix.

3. **Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?**

   La régression logistique est une somme : un coefficient fixe par variable. Une forêt fait la moyenne d'arbres où l'effet d'une variable dépend des autres. Il n'y a pas de coefficient, il faut une autre méthode, comme SHAP.

4. **Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**

   Le code est bon mais le modèle a changé, sans doute à cause des données : colonne inversée, unité différente, étiquettes fausses ou dérive. Il faut comparer les données avant de publier le modèle.

## 7. Le rendu Git

_(à compléter par Ayman)_ Branche, commit et lien de la pull request.

## 8. Ce qui reste flou

_(à compléter par Ayman)_
