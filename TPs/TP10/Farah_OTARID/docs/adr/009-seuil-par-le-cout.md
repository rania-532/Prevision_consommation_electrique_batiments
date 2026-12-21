# ADR 009 : choix du seuil d'alerte par le coût

Date : 21/12/2026 · Auteurs : Équipe MaintAI

## Contexte
Le chef d'atelier constate trop de pannes imprévues avec le seuil par défaut de 0,30 (34 pannes ratées sur 1 000 relevés).
Une panne ratée (faux négatif) coûte 10 000 DH en arrêt de production et réparation d'urgence, tandis qu'une fausse alerte (faux positif) coûte 1 500 DH d'inspection préventive.
Il faut choisir un seuil d'alerte qui minimise le coût total pour l'atelier plutôt que de maximiser une métrique symétrique comme l'exactitude ou le F1.

## Options étudiées
Mesures sur les 1 000 relevés du jeu de test (`python -m maintai.evaluation --cout-panne 10000 --cout-alerte 1500`) :

| Option | Seuil | VP | FP | FN | VN | Rappel | Précision | F1 | Coût (DH) |
|---|---|---|---|---|---|---|---|---|---|
| 1. Seuil précédent | 0,30 | 102 | 62 | 34 | 802 | 0,750 | 0,622 | 0,680 | 433 000 |
| 2. Meilleur F1 | 0,35 | 98 | 53 | 38 | 811 | 0,721 | 0,649 | 0,683 | 459 500 |
| 3. Seuil le moins cher | 0,15 | 119 | 119 | 17 | 745 | 0,875 | 0,500 | 0,636 | 348 500 |

- **Option 1 (seuil 0,30)** : compromis historique, mais laisse passer 34 pannes sur 136 (rappel 0,750), soit 84 500 DH de surcoût par rapport au minimum.
- **Option 2 (seuil 0,35, meilleur F1 = 0,683)** : le F1 traite faux positifs et faux négatifs à poids égal, ce qui est inadapté quand une panne coûte 6,67 fois plus cher qu'une fausse alerte ; il coûte 459 500 DH (+111 000 DH par rapport à 0,15).
- **Option 3 (seuil 0,15, le moins cher mesuré)** : proche du seuil théorique `1500 / (10000 + 1500) = 0,130`, il minimise le coût total à 348 500 DH tout en garantissant un rappel de 0,875 (≥ 0,85) et une précision de 0,500 (≥ 0,45).

## Décision
Adopter le seuil **0,15** par défaut (`MAINTAI_THRESHOLD = 0.15` dans `maintai/config.py`), car c'est le seuil qui minimise le coût total des erreurs sur le jeu de test (348 500 DH pour 1 000 relevés, soit une économie de 84 500 DH par rapport à 0,30 et de 111 000 DH par rapport au meilleur F1).

## Conséquences
- **Impact opérationnel pour l'atelier** : sur 1 000 relevés, l'équipe reçoit 238 alertes (119 + 119) au lieu de 164 (102 + 62), soit environ une alerte sur deux qui correspond à une vraie panne (précision 0,500), mais le nombre de pannes imprévues est divisé par deux (17 au lieu de 34).
- **Qualité minimale** : le modèle respecte les critères de comportement retenus (`rappel >= 0,85` et `precision >= 0,45` dans `tests/test_comportement.py`).
- **Surveillance** : si le coût d'une panne ou d'une inspection évolue, ou si la calibration du modèle change après réentraînement sur de nouvelles données, il faudra relancer `python -m maintai.evaluation` et réviser ce seuil.
