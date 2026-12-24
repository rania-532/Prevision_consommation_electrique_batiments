# ADR 007 : taille des morceaux pour la recherche dans les documents

Date : 7/12/2026 · Auteurs : Ayman Mahboub

## Contexte
L'assistant doit retrouver, dans 17 documents de maintenance (environ 2 400 mots), le passage qui répond à
un technicien. La taille des morceaux décide si ce passage est retrouvé, et s'il reste compréhensible seul.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl`, avec `qwen3-embedding:0.6b`, sur mon PC.

| Taille, chevauchement | Morceaux | Index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30 mots, 10 | 120 | 84 | 8/15 | 12/15 |
| 60 mots, 15 | 56 | 68 | 9/15 | 13/15 |
| 150 mots, 30 | 22 | 59 | 10/15 | 13/15 |

1. 30 mots : précis, mais le morceau perd son contexte. C'est le moins bon sur les deux mesures.
2. 60 mots : même hit@3 que 150 mots, avec des textes plus courts à donner au LLM.
3. 150 mots : le meilleur hit@1 et l'index le plus rapide, mais un détail peut être noyé dans le morceau.

## Décision
150 mots avec un chevauchement de 30 : meilleur hit@1, et hit@3 égal à celui de 60 mots.

## Conséquences
- Trois morceaux ajoutent environ 450 mots à la consigne du LLM : la réponse sera plus lente qu'avec 60 mots.
- Deux questions restent ratées : les chiffons pleins d'huile et la courroie du compresseur C1. Leur réponse
  est dans des documents qui parlent de beaucoup de sujets.
- L'écart avec 60 mots tient à une seule question sur 15 : à mesurer de nouveau avec plus de questions.
