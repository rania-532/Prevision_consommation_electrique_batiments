# ADR 005 : choix du modèle de prévision

**Statut** : accepté
**Date** : 11/12/2026 · **Auteur(e)** : Imane
**Preuves** : `monprojet/train.py` (`comparer`, `predire_par_batiment`), `tests/test_modeles.py`

## Contexte

Il faut un modèle qui bat la meilleure baseline (ADR 004) sur 20 bâtiments de tailles et d'usages différents, avec des retards partiellement disponibles (`lag_24` seulement de 0 h à 10 h) et une relation à la météo non linéaire (notebook 04, section 4).

## Options considérées

| # | Option | Pour | Contre |
|---|---|---|---|
| A | Ridge (global) | simple, rapide, lisible | linéaire ; ne gère pas les NaN de `lag_24` (donc sans `lag_24`) |
| B | LightGBM (global) | non-linéaire, gère les NaN, très utilisé sur ce type de données (compétition ASHRAE) | plus d'hyperparamètres |
| C | LightGBM + météo mesurée | exploite la température | la météo est mesurée, pas prévue : résultat optimiste |
| D | Un modèle par bâtiment | s'adapte à chaque bâtiment | 20 modèles, peu de données chacun (≈ 6 200 lignes d'entraînement) |

Les modèles par réseau récurrent et la prévision par intervalle ne sont pas étudiés avant d'avoir un LightGBM propre.

## Décision

On retient **LightGBM global sans météo** (option B), les 20 bâtiments dans un seul modèle. Il a la plus faible MAE en % sur la validation (7,91 %) et bat la meilleure baseline (`baseline_semaine`, 10,20 %) de 22 % en relatif. Avec la météo mesurée (option C), la MAE est de 7,97 % : l'écart est de 0,8 % en relatif, sous le seuil de 2 % de la règle d'équipe, donc on garde le modèle le plus simple, et on évite d'utiliser une météo qui ne sera pas connue à 11 h en production. Un modèle par bâtiment (option D) est moins bon que le modèle global (8,56 % au mieux).

Résultats sur la **validation** (octobre à décembre 2016) :

| Prévision | MAE (kWh) | RMSE (kWh) | MAE (%) |
|---|---|---|---|
| baseline_veille | 13,25 | 25,45 | 10,82 |
| baseline_semaine | 12,49 | 26,19 | 10,20 |
| ridge | 11,50 | 21,04 | 9,39 |
| lightgbm | 9,69 | 18,93 | 7,91 |
| lightgbm_meteo | 9,76 | 18,59 | 7,97 |
| un modèle par bâtiment (LightGBM + météo, le meilleur des 3 essayés) | 10,48 | 21,33 | 8,56 |

MAE en % sur la validation des 3 bâtiments à fort changement 2016 → 2017 :

| Bâtiment | baseline_semaine | LightGBM global | LightGBM + météo | LightGBM par bâtiment |
|---|---|---|---|---|
| `Fox_assembly_Lakeisha` | 31,34 | 26,83 | 26,84 | 30,57 |
| `Fox_office_Berniece` | 16,33 | 15,39 | 15,39 | 17,31 |
| `Fox_education_Kendrick` | 36,81 | 34,31 | 35,13 | 31,05 |

- Météo : écart quasi nul (7,91 % contre 7,97 %), la température n'apporte rien de plus que les retards et le calendrier sur cette période.
- Global ou par bâtiment : le modèle global gagne sur l'ensemble (7,91 % contre 8,56 % à 9,59 %), mais le modèle par bâtiment est meilleur pour `Fox_education_Kendrick` (31,05 % contre 34,31 %). Pistes si on veut aller plus loin : un modèle dédié pour ce seul bâtiment.
- Ces 3 bâtiments restent nettement moins bien prévus que la moyenne (15 à 34 % contre 7,91 %) : le résultat global cache de gros écarts entre bâtiments.


## Résultat final sur le test 2017

Évaluation unique (`python -m monprojet.train --test`), modèles entraînés sur 2016 entier, mêmes lignes pour tous.

| Prévision | MAE (kWh) | RMSE (kWh) | MAE (%) |
|---|---|---|---|
| baseline_veille | 12.31 |  23.61 | 10.08 |
| baseline_semaine |10.65 | 20.60 | 8.72 |
| ridge | 9.87 |  17.20 |  8.08 |
| lightgbm | 8.28   | 15.24 |6.78|
| lightgbm_meteo | 8.31 |15.19  | 6.80 |

Critère de l'ADR 004 : MAE lightgbm / MAE de la meilleure baseline (baseline_semaine) = 8,28 / 10,65 = 77,7 %. Seuil : 90 %.
**Verdict : accepté.** Le modèle réduit de 22,3 % la MAE de la meilleure baseline sur 2017.

Lecture :
- Le rapport (77,7 %) est quasi identique à celui de la validation (77,6 %) : le gain ne dépend pas de la période choisie pour régler le modèle.
- Les MAE en % sont plus basses sur 2017 que sur la validation (lightgbm 6,78 % contre 7,91 %), mais les baselines aussi (8,72 % contre 10,20 %) : l'année 2017 est globalement plus facile à prévoir que octobre à décembre 2016, et la comparaison pertinente est le rapport, pas la valeur absolue.
- Ridge (9,87 / 10,65 = 92,7 %) ne passe pas le seuil, ce qui confirme que la non-linéarité est nécessaire.
- La météo n'apporte rien : 6,80 % avec contre 6,78 % sans, comme sur la validation. Le choix du modèle sans météo est confirmé sur des données jamais vues.

## Conséquences

- (+) Modèle sauvegardé dans `models/lightgbm.joblib` (hors Git, versionné avec DVC).
- (+) Évaluation finale sur 2017 faite une seule fois, avec `python -m monprojet.train --test` ; le modèle sauvegardé utilise `COLS_LGBM` (sans météo).
- (−) Le gain avec la météo serait surestimé tant que la météo est mesurée et non prévue : c'est une raison de plus de ne pas la retenir.
- (−) Un fichier `.joblib` exécute du code à la lecture : on ne charge que nos propres modèles.
- (−) Un seul site (Fox) : la généralisation à d'autres climats n'est pas testée.