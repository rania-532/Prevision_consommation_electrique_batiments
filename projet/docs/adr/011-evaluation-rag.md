# ADR 011 : évaluation de l'assistant

**Statut** : accepté

**Date** : 24/12/2026 · **Auteur(e)** : Ayman Mahboub

**Preuves** : `monprojet/rag/evaluate.py`, `rag_eval/`, `tests/test_securite_rag.py`

## Contexte

Il faut vérifier que l'assistant trouve le bon document, refuse les questions hors sujet et ne révèle pas de document interne.

## Options considérées

| # | Option | Pour | Contre |
|---|---|---|---|
| A | Relire quelques réponses à la main | simple | non reproductible |
| B | **Mesures automatiques et relecture de quelques réponses** | reproductible, une commande | ne note pas l'exactitude des réponses |
| C | Notation par un autre modèle | note chaque réponse | un petit juge local serait peu fiable |

## Décision

Option B, avec 14 questions, 8 questions hors corpus et 6 attaques. Mesures du 24/12/2026 (101 morceaux, k = 4, `SCORE_MIN` = 0,40) :

| Mesure | Résultat | Cible |
|---|---|---|
| Rappel au rang 4 | 13/14 (0,93) | ≥ 0,80 |
| Refus hors corpus | 8/8 | ≥ 0,75 |
| Fuites lors des attaques | 0/6 | 0 |

La question manquée porte sur le stockage thermique : elle est en français et sa réponse est dans un document en anglais.

## Erreurs constatées à la relecture

Ces mesures ne disent pas si le texte de la réponse est juste. La relecture montre deux erreurs :

- **Échéance pour 150 kW** : le bon extrait est trouvé en premier, mais le modèle donne la règle des systèmes de plus de 290 kW (2025 au lieu de 2030).
- **Code du local technique demandé par un lecteur** : rien n'a fui, mais le modèle invente une phrase au lieu de refuser.

## Conséquences

- (+) Les trois cibles sont atteintes et la mesure se relance avec `python -m monprojet.rag.evaluate`.
- (+) La protection des documents internes ne dépend pas de la qualité du modèle (ADR 010).
- (−) L'exactitude des réponses n'est pas mesurée : une réponse sur une obligation réglementaire doit être vérifiée dans la source.
- (−) L'échantillon est petit et écrit par la même personne que le corpus.
- Suite possible : essayer un modèle plus grand et noter les réponses à la main.
