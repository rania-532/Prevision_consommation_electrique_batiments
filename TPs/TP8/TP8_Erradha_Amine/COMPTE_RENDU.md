# Compte rendu · TP8 : LLM et recherche dans les documents

**Membre :** Erradha Amine · **Date :** 07/12/2026

## Réalisé
Extraction d'incident (`llm.py`, schéma imposé, une reprise) et recherche (`rag/index.py`). Le corpus, `rag_eval/` et `messages.txt` viennent du dépôt.

Choix : TF-IDF sur n-grammes à la place d'embeddings, pour fonctionner hors ligne. **Vérifier que l'énoncé l'accepte.**

## Mesures
```
30 mots : hit@1=0.73 hit@3=0.87 (15 questions)
80 mots : hit@1=0.73 hit@3=0.87 (15 questions)
150 mots : hit@1=0.67 hit@3=0.87 (15 questions)
```

**À FAIRE : avec Ollama, traiter les 5 messages avec et sans schéma et noter le nombre de réponses valides.**

## Compréhension
1. Le LLM est un paramètre pour le remplacer par un faux dans les tests ; la CI n'a pas Ollama.
2. Non : ce test prouve la logique de reprise, pas que le vrai modèle corrige.
3. Deux représentations différentes ne sont pas comparables.
4. Un score isolé ne signifie rien : il se compare sur des questions connues.

## Tests (Linux, Python 3.12)
```
35 passed, 1 warning in 2.41s
```

## Git
Pull request : [À REMPLIR] · Tag tp8 : [À REMPLIR] · Relecture : [À REMPLIR]

## Ce qui reste flou
[À REMPLIR]
