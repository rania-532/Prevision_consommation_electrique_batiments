# ADR 008 : découpage et recherche

**Statut** : accepté

**Date** : 24/12/2026 · **Auteur(e)** : Ayman Mahboub

**Preuves** : `monprojet/rag/index.py`, `rag_eval/questions.jsonl`, `tests/test_rag.py`

## Contexte

Les documents sont trop longs pour être donnés en entier au modèle. Il faut les découper, puis retrouver les morceaux utiles à une question.

## Options considérées

Découpage par paragraphes entiers, sans recouvrement, avec `qwen3-embedding:0.6b` et k = 4. Mesures du 24/12/2026 sur 14 questions :

| Taille maximale | Morceaux | Rappel au rang 4 | Bon fichier au rang 1 |
|---|---|---|---|
| 500 caractères | 163 | 13/14 | 12/14 |
| **800 caractères** | 101 | 13/14 | 12/14 |
| 1 200 caractères | 68 | 12/14 | 11/14 |

Pour le stockage, une base vectorielle (Chroma, FAISS) a été écartée : une centaine de vecteurs se compare directement avec numpy.

## Décision

800 caractères et k = 4. Le rappel est le même qu'à 500 caractères, avec des extraits plus complets et moins de morceaux. L'index se compose de `index/morceaux.jsonl` et `index/vecteurs.npy`. Il n'est pas dans Git : il se reconstruit.

## Conséquences

- (+) Aucun service ni dépendance de plus pour la recherche.
- (+) Un paragraphe n'est coupé que s'il dépasse la taille maximale.
- (−) Une question d'écart sur 14 : la différence entre les tailles est faible et l'échantillon petit.
- (−) La question manquée à 500 et à 800 est en français alors que la réponse est dans un document en anglais.
- (−) L'indexation prend environ 3 minutes sur un PC sans carte graphique. Les textes partent par lots de 8 pour rester sous le délai de 120 s.
