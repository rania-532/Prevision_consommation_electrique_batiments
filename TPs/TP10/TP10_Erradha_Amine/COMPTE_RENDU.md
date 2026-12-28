# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Membre :** Erradha Amine · **Date :** 21/12/2026


## Seuil par le coût
```
seuil 0.14 : coût test 329000 DH
seuil 0.30 : coût test 433000 DH
seuil 0.50 : coût test 622000 DH
seuil retenu : 0.14
```
Une panne ratée coûte plus qu'une fausse alerte : le seuil optimal descend sous 0,5.

## Explication et tests de comportement
`explain.py` donne base et contributions (somme = logit). Les tests vérifient que le risque croît avec chaque variable. L'explication n'est pas exposée dans l'API. Fiche : `docs/model_card.md`.

## Compréhension
1. Non : à exactitude égale, il détecte des pannes que la baseline rate toutes ; l'exactitude est trompeuse sur des classes déséquilibrées.
2. 0,5 n'a aucun sens économique ; voir les coûts ci-dessus.
3. Une forêt n'est pas additive : il faut par exemple des valeurs SHAP.
4. Les données ou la relation apprise ont changé : le code est correct, le comportement non.

## Tests (Linux, Python 3.12)
```
43 passed, 1 warning in 2.49s
```

## Git
Pull request : [À REMPLIR] · Tag tp10 : [À REMPLIR] · Relecture : [À REMPLIR]

## Ce qui reste flou
[À REMPLIR]
