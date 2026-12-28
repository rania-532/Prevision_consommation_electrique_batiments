# ADR 001 : validation des relevés et modèle absent

Auteur : Erradha Amine

## Contexte
Des mesures impossibles ne doivent pas atteindre le modèle, et le modèle peut manquer au démarrage.

## Décision
- Bornes physiques dans Pydantic (-40 à 150 °C, 0 à 50 mm/s, 0 à 100 %, 0 à 200 000 h).
- Sans modèle, l'API démarre et `/v1/predict` répond 503 ; `/health` l'indique.

## Conséquences
Les bornes apparaissent dans `/docs`. La supervision doit lire `model_loaded`, pas seulement le code 200.
