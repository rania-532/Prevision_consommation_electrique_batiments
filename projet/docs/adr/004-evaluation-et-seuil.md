# ADR 004 : évaluation, baselines et critère d'acceptation
 
**Statut** : final
**Date** : 08/12/2026 ·
**Preuves** : `monprojet/train.py` (`evaluer`, `baseline_veille`, `baseline_semaine`), `tests/test_evaluation.py`
 
## Contexte
 
Comparer des modèles n'a de sens que sur les mêmes lignes, avec la même métrique et contre une référence sans machine learning. Les 20 bâtiments ont des surfaces de 898 à 51 395 m² : une erreur en kWh est dominée par les gros bâtiments.
 
## Options considérées
 
| Question | Options | Choix |
|---|---|---|
| Métrique principale | MAE · RMSE · MAPE | MAE en kWh : même unité que la cible, robuste aux pics |
| Métriques complémentaires | MAE en % · RMSE | MAE en % de la consommation moyenne (comparer les bâtiments) et RMSE (pénalise les gros écarts) |
| MAPE | oui · non | non : divisions par des valeurs proches de 0 la nuit |
| Baselines | veille · semaine passée · moyenne des 4 dernières semaines | veille (repli sur l'avant-veille si `lag_24` inconnu) et semaine passée |
| Lignes évaluées | toutes · évaluables | `masque_lignes_communes` : mêmes lignes pour tous |
 
## Décision
 
- Baseline « veille » : `lag_24` si connu à 11 h, sinon `lag_48`. Baseline « semaine » : `lag_168`.
- Métriques : MAE (kWh), RMSE (kWh), MAE en % de la moyenne, globales puis par bâtiment.
- Résultats des baselines sur la **validation** (octobre à décembre 2016, 20 bâtiments) :
 
| Prévision | MAE (kWh) | RMSE (kWh) | MAE (%) |
|---|---|---|---|
| baseline_veille | 13.25 | 25.45 | 10.82 |
| baseline_semaine | 12.49 | 26.19  | 10.20 |
 
- **Critère d'acceptation** : le modèle retenu est accepté si sa MAE sur le test 2017 est inférieure ou égale à **90 %** de la MAE de la meilleure baseline, sur les lignes évaluables communes des 20 bâtiments du site Fox.
- Justification du 90 % : [à remplir : écart observé entre la meilleure baseline et le meilleur modèle sur la validation, et pourquoi ce seuil est ambitieux mais atteignable].
 
### MAE en % par bâtiment — baseline semaine

| Bâtiment | MAE (%) |
|---|---:|
| Fox_assembly_Carlos | 13.47 |
| Fox_assembly_Kathie | 29.91 |
| Fox_assembly_Lakeisha | 31.34 |
| Fox_education_Andre | 4.70 |
| Fox_education_Charles | 20.96 |
| Fox_education_Jaclyn | 5.03 |
| Fox_education_Kendrick | 36.81 |
| Fox_education_Lesley | 27.27 |
| Fox_education_Melinda | 9.64 |
| Fox_education_Miguelina | 16.45 |
| Fox_lodging_Helen | 12.26 |
| Fox_lodging_Jina | 6.37 |
| Fox_lodging_Stephen | 9.51 |
| Fox_office_Berniece | 16.33 |
| Fox_office_Brandy | 17.45 |
| Fox_office_Margarita | 13.59 |
| Fox_office_Rowena | 11.71 |
| Fox_office_Zachary | 19.99 |
| Fox_public_Lauren | 8.85 |
| Fox_public_Martin | 6.22 |

## Conséquences
 
- (+) Comparaison équitable : un modèle ne peut pas gagner en évaluant des lignes plus faciles.
- (+) Le seuil est fixé avant de regarder 2017.
- (−) La MAE globale reste dominée par les gros bâtiments : toujours lire aussi la MAE en % et la MAE par bâtiment.
- (−) - Justification du 90 % : seuil fixé comme objectif d'amélioration par rapport à la meilleure baseline. Il impose une réduction d'au moins 10 % de la MAE. Son caractère atteignable devra être vérifié à partir des résultats des modèles sur la validation, avant toute évaluation finale sur le test 2017.