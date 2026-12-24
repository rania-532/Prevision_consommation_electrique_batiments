# Fiche du modèle : MaintAI

Version : 1.0.0 · Date : 21/12/2026 · Auteur : Ayman Mahboub

## Ce que fait le modèle
Il estime la probabilité de panne d'une machine à partir d'un relevé de quatre capteurs, et déclenche une
alerte au-dessus d'un seuil. C'est une régression logistique (C = 1) sur des variables standardisées.

## Données
- 5 000 relevés **synthétiques** générés par `maintai/dataset.py` (graine 42), dont 13,6 % de pannes.
- 4 000 relevés pour l'entraînement, 1 000 pour le test.
- Variables : `temperature_c` (°C), `vibration_mm_s` (mm/s), `load_pct` (%), `runtime_hours` (heures).

## Performances
Sur les 1 000 relevés de test, au seuil 0,15 :

| Mesure | Modèle | Toujours « pas de panne » |
|---|---|---|
| Rappel | 0,875 | 0 |
| Précision | 0,500 | 0 |
| Exactitude | 0,864 | 0,864 |
| Coût (DH) | 348 500 | 1 360 000 |

Sur 136 pannes, 119 sont annoncées et 17 ratées ; il y a 119 fausses alertes.

## Seuil d'alerte
Seuil utilisé : 0,15

C'est le moins cher pour une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH (ADR 009).

## Ce qui compte pour le modèle
| Variable | Coefficient | Baisse de l'AUC par permutation |
|---|---|---|
| `vibration_mm_s` | 2,164 | 0,264 |
| `temperature_c` | 1,370 | 0,065 |
| `load_pct` | 1,248 | 0,065 |
| `runtime_hours` | 0,718 | 0,018 |

`POST /v1/explain` donne la contribution de chaque variable pour un relevé.

## Limites
- Données synthétiques : ces performances ne disent rien d'un vrai atelier.
- Une alerte sur deux est fausse, et une panne sur huit est ratée.
- Un relevé isolé : le modèle ne voit ni l'évolution dans le temps, ni le type de machine.
- Une contribution décrit le calcul du modèle ; elle ne prouve pas la cause de la panne.

## Usage prévu
Aider à choisir les machines à contrôler en premier. Un technicien décide toujours.
Ne pas l'utiliser pour arrêter une machine automatiquement ni pour remplacer les contrôles de sécurité.
À réévaluer si les données dérivent (`python -m maintai.drift`) ou si les coûts changent.
