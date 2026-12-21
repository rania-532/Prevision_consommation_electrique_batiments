# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 21/12/2026 · Équipe : Équipe MaintAI

## Ce que fait le modèle
MaintAI reçoit un relevé ponctuel de quatre capteurs d'une machine industrielle et estime la probabilité de panne (entre 0 et 1), accompagnée d'un booléen d'alerte lorsque le seuil est atteint.
Il s'agit d'un pipeline scikit-learn (`StandardScaler` suivi d'une `LogisticRegression`) exposé via l'API FastAPI (`/v1/predict` et `/v1/explain`).
Le modèle fournit une aide à la décision : c'est le chef d'équipe ou le technicien de maintenance qui décide de l'inspection ou de l'arrêt de la machine.

## Données
- **Origine** : jeu de données synthétique généré par `python -m maintai.dataset` (`data/sensors.csv`, graine `SEED = 42`).
- **Volume** : 5 000 relevés au total, découpés de façon stratifiée (`stratify=failure`) en 4 000 relevés d'entraînement (80 %) et 1 000 relevés de test (20 %).
- **Variables d'entrée (`FEATURES`)** :
  - `temperature_c` : température du moteur (°C)
  - `vibration_mm_s` : vitesse de vibration (mm/s)
  - `load_pct` : charge (% de la capacité nominale)
  - `runtime_hours` : heures de fonctionnement cumulées (h)
- **Cible (`TARGET`)** : `failure` (binaire `0` / `1`), taux de panne de 13,6 % (136 pannes pour 1 000 relevés en test).

## Performances
Mesures sur les 1 000 relevés du jeu de test au seuil retenu (0,15), comparées à la baseline « jamais de panne » (`DummyClassifier(strategy="most_frequent")`) :

| Métrique | MaintAI (seuil 0,15) | Baseline « jamais de panne » |
|---|---|---|
| Exactitude (accuracy) | 0,864 | 0,864 |
| Rappel (recall) | 0,875 (119 / 136 pannes détectées) | 0,000 |
| Précision (precision) | 0,500 (119 / 238 alertes fondées) | 0,000 |
| F1 | 0,636 | 0,000 |

L'exactitude seule est trompeuse en raison du déséquilibre des classes (86,4 % de machines saines) : la baseline obtient 0,864 sans détecter aucune panne, alors que MaintAI détecte 87,5 % des pannes.

## Seuil d'alerte
Seuil utilisé : 0,15

Le seuil a été choisi par minimisation du coût métier (ADR 009, `docs/adr/009-seuil-par-le-cout.md`), avec un coût de 10 000 DH par panne ratée (faux négatif) et de 1 500 DH par fausse alerte (faux positif).
Sur les 1 000 relevés de test, le seuil 0,15 est le moins cher (348 500 DH : 17 pannes ratées et 119 fausses alertes), contre 433 000 DH au seuil précédent (0,30) et 459 500 DH au seuil du meilleur F1 (0,35). Il est proche du seuil théorique de 0,130.

## Ce qui compte pour le modèle
L'importance globale (coefficients de la régression logistique sur variables standardisées) et l'importance par permutation placent les quatre variables dans le même ordre :
1. `vibration_mm_s` (variable la plus influente)
2. `temperature_c`
3. `load_pct`
4. `runtime_hours`

Pour chaque alerte, la route `POST /v1/explain` calcule les valeurs SHAP exactes sur l'échelle du logit (`base + somme des contributions = logit`, puis `sigmoïde(logit) = probabilité`), triées par importance absolue décroissante.

## Limites
- **Données synthétiques** : le modèle est entraîné sur des relevés simulés ; ses performances et son calibrage doivent être réévalués dès l'arrivée de données réelles d'atelier.
- **Variables absentes** : le modèle n'observe pas l'historique de maintenance, l'âge des roulements, la qualité de lubrification, l'humidité ou le type exact de machine.
- **Plages d'entraînement et dérive** : les prédictions hors des plages d'entraînement (ou en cas de dérive des capteurs / changement de régime) ne sont pas fiables ; les explications locales décrivent le comportement du modèle et non la cause physique d'une panne.
- **Dépendance aux coûts** : le seuil 0,15 suppose un ratio de coût 10 000 DH / 1 500 DH ; tout changement de ces coûts impose de relancer `python -m maintai.evaluation`.

## Usage prévu
- **Usage prévu** : prioriser les inspections préventives et alerter l'équipe de maintenance lorsque les relevés capteurs indiquent un risque de panne dépassant le seuil configuré.
- **Usage exclu** : ne pas utiliser pour déclencher automatiquement un arrêt d'urgence matériel sans validation humaine, ni comme diagnostic physique de la cause racine d'une panne, ni en dehors du périmètre des quatre capteurs validés.
