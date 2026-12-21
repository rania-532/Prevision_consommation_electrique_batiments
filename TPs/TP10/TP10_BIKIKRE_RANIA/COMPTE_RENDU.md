# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** 4  ·  **Membres :** Bikikre Rania  ·  **Date :** 21/12/2026



---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
========= 28 failed, 105 passed, 4 warnings in 30.47s =========```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Manquer une panne coûte beaucoup plus cher qu'une fausse alerte. Il est donc préférable de déclencher une alerte même lorsque la probabilité estimée de panne est relativement faible, donc le seuil optimal devrait être inférieur à 0,3.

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

def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


    def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))

    def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités sont bien calibrées."""
    return cout_alerte / (cout_panne + cout_alerte)
    ```

Sortie de `python -m maintai.evaluation` :

```
==================== 9 passed, 2 warnings in 16.13s =====================```

…
| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le seuil qui maximise le F1 (0,35) cherche un équilibre entre le rappel et la précision, sans prendre en compte directement le coût financier des erreurs. En revanche, le seuil le moins cher (0,15) tient compte de la différence entre les conséquences d'une panne non détectée (10 000 DH) et celles d'une fausse alerte (1 500 DH). Il privilégie donc un rappel plus élevé (0,875), afin de détecter davantage de pannes, même si cela génère plus de fausses alertes. Il permet ainsi de réduire le coût total à 348 500 DH pour 1 000 relevés, contre 459 500 DH avec le seuil qui maximise le F1.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
python -m maintai.explain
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

L'ordre des variables est identique pour les deux méthodes d'évaluation 

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    clf = model.named_steps["clf"]
    coefficients = clf.coef_[0]

    return {
        feature: round(float(coef), 3)
        for feature, coef in zip(FEATURES, coefficients)
    }


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]

    # Standardisation du relevé avec le scaler du pipeline
    z = model.named_steps["scale"].transform(
        pd.DataFrame([releve])[FEATURES]
    )[0]

    # Contribution de chaque variable au logit
    contributions_brutes = {
        feature: float(coef) * float(valeur)
        for feature, coef, valeur in zip(FEATURES, clf.coef_[0], z)
    }

    # Tri des contributions par valeur absolue décroissante
    contributions_triees = dict(
        sorted(
            contributions_brutes.items(),
            key=lambda item: abs(item[1]),
            reverse=True,
        )
    )

    # Calcul de la base, du logit et de la probabilité
    base = float(clf.intercept_[0])
    logit = base + sum(contributions_brutes.values())
    probabilite = 1 / (1 + math.exp(-logit))

    return {
        "base": round(base, 3),
        "contributions": {
            feature: round(valeur, 3)
            for feature, valeur in contributions_triees.items()
        },
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")

    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )

    result = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(**result)```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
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

Cette machine présente un risque de panne très élevé de 95,53 %, principalement dû aux vibrations importantes, suivies de la température, de la charge et de la durée de fonctionnement ; je recommande donc de prioriser son inspection et une intervention préventive.


## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    normal = NORMAL.copy()
    augmente = NORMAL.copy()
    augmente[variable] += HAUSSES[variable]

    assert proba(model, augmente) > proba(model, normal)


def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))

    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    releve = {
        "temperature_c": 85.0,
        "vibration_mm_s": 9.0,
        "load_pct": 95.0,
        "runtime_hours": 19000,
    }

    assert proba(model, releve) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :
| Niveau                                                                                   | Fichiers                                                                                                          |
| ---------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| Données (colonnes attendues, fichier refusé, découpage stratifié)                        | `test_data.py`, `test_train.py`                                                                                   |
| Modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_evaluation.py`, `test_comportement.py`, `test_explain.py`                                  |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503)                 | `test_api.py`, `test_explain_api.py`, `test_assistant_api.py`, `test_security.py`                                 |
| Client et interface (le client Python, l'application Streamlit)                          | `test_client.py`, `test_cli.py`, `test_ui.py`                                                                     |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM)                    | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py`                                            |
| Livraison (paquet, Docker, CI, fiche du modèle)                                          | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py`, `test_monitoring.py`, `test_tracking.py` |



La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui 



## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

## 6. Questions de compréhension

**1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**

Non. L'exactitude seule est insuffisante lorsque les classes sont déséquilibrées. La baseline obtient 0,864 en prédisant systématiquement l'absence de panne, mais son rappel est nul. Le modèle MaintAI obtient également une exactitude de 0,864, tout en détectant 87,5 % des pannes grâce à un rappel de 0,875 au seuil de 0,15. Il est donc plus utile pour la détection des pannes.

**2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**

Le seuil de 0,5 n'est pas automatiquement le meilleur choix. Au seuil de 0,5, le modèle détecte 78 pannes, en manque 58 et génère 28 fausses alertes. Le coût total atteint 622 000 DH pour 1 000 relevés. Au seuil de 0,15, il détecte 119 pannes, en manque seulement 17 et génère 119 fausses alertes, pour un coût de 348 500 DH. Malgré davantage de fausses alertes, le seuil de 0,15 est préférable puisque le coût d'une panne non détectée est beaucoup plus élevé.

**3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?**

Le modèle de régression logistique calcule son logit comme une somme de contributions additives : une valeur de base à laquelle s'ajoutent les effets des variables. Cette décomposition est directement issue de son équation mathématique. Une forêt aléatoire combine plusieurs arbres de décision et leurs prédictions selon des règles non linéaires. Elle ne possède donc pas une équation additive unique de ce type. Des méthodes spécifiques comme SHAP peuvent être utilisées pour expliquer ses prédictions.

**4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**

Le nouvel entraînement a probablement modifié le comportement du modèle sans introduire d'erreur dans le fonctionnement du code. Cela peut provenir d'un changement dans les données d'entraînement, de leur distribution, des paramètres du modèle ou du processus d'entraînement. Les tests unitaires vérifient le fonctionnement des composants, tandis que les tests comportementaux vérifient les propriétés des prédictions. Il faut donc analyser les données, les métriques et les paramètres du nouvel entraînement.
## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

…

## 8. Ce qui reste flou

