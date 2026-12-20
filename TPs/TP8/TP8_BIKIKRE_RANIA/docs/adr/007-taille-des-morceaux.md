# ADR 007 : Choix de la taille des morceaux pour le RAG

Date : 07/12/2026 · Auteurs : BIKIKRE Rania

## Contexte

Le système RAG doit découper les documents en morceaux afin de retrouver les passages pertinents pour répondre aux questions. La taille des morceaux influence la précision de la recherche, le nombre de morceaux et le temps de construction de l'index.

## Options étudiées

1. **30 mots, chevauchement de 10 mots** : davantage de précision potentielle grâce à des passages courts, mais 118 morceaux et des résultats de recherche moins bons.
2. **60 mots, chevauchement de 15 mots** : compromis avec 55 morceaux, un hit@3 de 0,87 et un hit@1 de 0,60.
3. **150 mots, chevauchement de 30 mots** : seulement 22 morceaux, un hit@3 de 0,87, un hit@1 de 0,67 et un temps de construction plus court.

## Décision

Nous retenons une taille de **150 mots avec un chevauchement de 30 mots**. Cette configuration obtient le meilleur hit@1 (0,67), conserve le meilleur hit@3 (0,87, à égalité avec 60 mots) et nécessite moins de morceaux.

## Conséquences

Cette décision facilite la construction de l'index et améliore la pertinence du premier résultat. En revanche, les morceaux plus longs peuvent contenir davantage d'informations non pertinentes. Il faudra surveiller la qualité du contexte transmis au LLM lors de la génération des réponses.