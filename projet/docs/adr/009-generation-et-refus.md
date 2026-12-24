# ADR 009 : génération et refus

**Statut** : accepté

**Date** : 24/12/2026 · **Auteur(e)** : Ayman Mahboub

**Preuves** : `monprojet/rag/answer.py`, `monprojet/rag/evaluate.py`, `tests/test_answer.py`

## Contexte

L'assistant doit répondre à partir des extraits trouvés et refuser quand le corpus ne contient pas la réponse. Il doit fonctionner sur un PC sans carte graphique, sans envoyer de données à un service externe.

## Options considérées

| # | Option | Pour | Contre |
|---|---|---|---|
| A | Laisser le modèle décider seul du refus | rien à régler | peu fiable avec un petit modèle |
| B | **Seuil de score, puis consigne de refus** | une question hors sujet est refusée sans appeler le modèle | seuil à calibrer |
| C | Modèle hébergé en ligne | réponses de meilleure qualité | données envoyées à un tiers, clé payante |

## Décision

Option B avec `qwen2.5:1.5b`, température 0. Le seuil `SCORE_MIN` vaut 0,40 : la question hors corpus la plus proche obtient 0,339 et la question du corpus la moins bien notée 0,447.

Un rappel plus strict des consignes à la fin du message a été essayé sur trois questions. Le modèle a alors tout refusé, même une question à laquelle il répondait correctement. Ce rappel n'est pas gardé.

## Conséquences

- (+) Une question hors sujet est refusée tout de suite, sans calcul inutile.
- (+) Les sources affichées viennent de la recherche, pas du modèle : elles ne peuvent pas être inventées.
- (−) Le modèle peut mal lire un bon extrait (erreurs constatées dans l'ADR 011). L'interface demande de vérifier la source.
- (−) Le modèle ne cite pas toujours le fichier dans son texte, malgré la consigne.
- (−) Le seuil est réglé sur les questions qui servent aussi à l'évaluation : il est à confirmer sur de nouvelles questions.
