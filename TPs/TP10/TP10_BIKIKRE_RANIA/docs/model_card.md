# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0
**Date :** 21/12/2026  
**Équipe :** BIKIKRE Rania

## Ce que fait le modèle

MaintAI utilise un modèle de régression logistique pour estimer la probabilité de panne d'une machine à partir de quatre mesures issues de ses capteurs. Il retourne une probabilité comprise entre 0 et 1, comparée à un seuil pour déterminer si une alerte doit être déclenchée. La décision d'inspection ou d'intervention reste à la charge du technicien.

## Données

Les données utilisées sont synthétiques et générées pour le projet. Le jeu contient 5 000 relevés, avec un taux de panne de 13,6 %.

Les quatre variables d'entrée sont :
- `temperature_c` : température en degrés Celsius (°C).
- `vibration_mm_s` : niveau de vibration en millimètres par seconde (mm/s).
- `load_pct` : taux de charge en pourcentage (%).
- `runtime_hours` : durée de fonctionnement en heures (h).

La variable cible est `failure` : elle indique si une panne est présente (1) ou non (0).

Le découpage stratifié est composé de 4 000 relevés pour l'entraînement et de 1 000 pour le test.

## Performances

Sur le jeu de test, au seuil de 0,15, le modèle obtient :

| Métrique | Modèle | Baseline (jamais de panne) |
|---|---:|---:|
| Exactitude | 0,864 | 0,864 |
| Rappel | 0,875 | 0,000 |
| Précision | 0,500 | — |

Le modèle détecte 87,5 % des pannes du jeu de test, contrairement à la baseline qui ne détecte aucune panne. L'exactitude seule ne suffit donc pas à évaluer son utilité.

## Seuil d'alerte

**Seuil utilisé : 0,15**

Le seuil a été choisi à partir d'une analyse des coûts des faux négatifs et des fausses alertes, présentée dans l'ADR 009.

- Coût d'une panne non détectée : 10 000 DH.
- Coût d'une fausse alerte : 1 500 DH.
- Coût mesuré au seuil de 0,15 : 348 500 DH pour 1 000 relevés.
- Rappel obtenu : 0,875.
- Précision obtenue : 0,500.

Ce seuil privilégie la détection des pannes tout en respectant les exigences minimales de rappel et de précision.

## Ce qui compte pour le modèle

L'analyse des coefficients et de l'importance par permutation classe les variables dans l'ordre suivant :

1. `vibration_mm_s` : variable la plus importante.
2. `temperature_c`.
3. `load_pct`.
4. `runtime_hours`.

L'endpoint `/v1/explain` permet de consulter la probabilité estimée, la valeur de base et les contributions individuelles des variables au logit. Il aide ainsi à comprendre les facteurs qui influencent une alerte.

## Limites

- Les données sont synthétiques et ne représentent pas nécessairement toutes les conditions réelles d'un atelier industriel.
- Le modèle utilise uniquement quatre variables et ne prend pas en compte d'autres facteurs possibles, comme l'âge de la machine, son historique de maintenance ou les conditions ambiantes.
- Les prédictions peuvent être moins fiables pour des valeurs très éloignées de celles présentes dans les données d'entraînement.
- Les performances dépendent de la qualité et de la représentativité des relevés fournis.

## Usage prévu

Le modèle est destiné à assister les techniciens dans la surveillance des machines et à prioriser les inspections préventives. Il constitue un outil d'aide à la décision et non un système de diagnostic autonome. Une alerte doit être examinée par un technicien avant toute intervention.