# Compte rendu · TP4 : MaintAI devient un package

**Membre :** Amine Erradha · **Date :** 09/11/2026

## Réalisé
- `pyproject.toml`, point d'entrée `maintai-predict`, wheel `maintai-0.2.0` construit (`python -m build`) et installé dans un venv vide.

## Compréhension
1. requirements.txt fige un environnement reproductible ; `dependencies` déclare les compatibilités minimales du paquet.
2. `pip install -e .` pointe vers les sources (modifications immédiates) ; le wheel installe une copie figée.
3. Un point d'entrée associe une commande à une fonction ; pip crée l'exécutable dans `Scripts\` (Windows) ou `bin/` du venv.

## Tests (Linux, Python 3.12)
```
30 passed, 1 warning in 4.14s
```

## Git
Pull request : branche `tp4/erradha-amine` (PR à ouvrir : https://github.com/rania-532/Prevision_consommation_electrique_batiments/pull/new/tp4/erradha-amine) · Tag tp4 : oui (présent sur GitHub) · Relecture : en attente

## Ce qui reste flou
Rien de particulier.
