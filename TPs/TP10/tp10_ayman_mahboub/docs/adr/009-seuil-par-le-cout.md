# ADR 009 : choisir le seuil d'alerte par le coût

Date : 21/12/2026 · Auteurs : Ayman Mahboub

## Contexte
Le seuil 0,3 utilisé depuis le TP1 n'a jamais été justifié. Or les deux erreurs n'ont pas le même prix :
une panne ratée coûte 10 000 DH, une fausse alerte 1 500 DH (coûts donnés dans l'énoncé).

## Options étudiées
Mesures sur les 1 000 relevés de test (136 pannes), régression logistique, C = 1.

| Option | Seuil | Rappel | Précision | Fausses alertes | Pannes ratées | Coût (DH) |
|---|---|---|---|---|---|---|
| 1. Garder l'ancien seuil | 0,30 | 0,750 | 0,622 | 62 | 34 | 433 000 |
| 2. Meilleur F1 | 0,35 | 0,721 | 0,649 | 53 | 38 | 459 500 |
| 3. Coût minimal | 0,15 | 0,875 | 0,500 | 119 | 17 | 348 500 |

Le seuil théorique est 1 500 / (1 500 + 10 000) = 0,130, proche de 0,15.

## Décision
Seuil 0,15 : le moins cher, 84 500 DH de moins que 0,30 sur les 1 000 relevés de test.
Pour ne pas dépendre du seul jeu de test, le calcul a été refait par validation croisée (5 plis) sur les
4 000 relevés d'entraînement : 0,15 est encore le moins cher.

## Conséquences
- Deux fois moins de pannes ratées (17 au lieu de 34), mais 238 alertes au lieu de 164 : une sur deux est fausse.
- L'atelier doit pouvoir absorber ces contrôles ; trop de fausses alertes finissent par être ignorées.
- Le seuil dépend des coûts : s'ils changent, relancer `python -m maintai.evaluation`.
- Le seuil est enregistré à l'entraînement dans `model_info.json` : réentraîner après l'avoir modifié.
