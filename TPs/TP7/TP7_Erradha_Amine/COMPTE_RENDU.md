# Compte rendu · TP7 : CI, surveillance et déploiement

**Membre :** Erradha Amine · **Date :** 30/11/2026

## Réalisé
CI (`ci.yml`), journal JSON des requêtes (`monitoring.py`), dérive PSI (`drift.py`, seuil 0,2).

**À FAIRE : copier `ci.yml` dans `/.github/workflows/` à la racine, vérifier l'onglet Actions, publier un tag v*.** Resté dans le dossier du TP, il n'est pas lu par GitHub.

## Comparaison
MLflow + Docker + GitHub Actions : léger, suffisant pour MaintAI. Kubeflow : pipelines sur Kubernetes, trop lourd ici. Azure ML : service géré, coût et dépendance au fournisseur. Recommandation : la première option.

## Compréhension
1. La CI vérifie style et tests, pas la qualité sur des données réelles.
2. Un tag désigne une version voulue ; chaque push n'est pas une livraison.
3. Le jeton GITHUB_TOKEN est fourni par GitHub à l'exécution.
4. Seule la surveillance du modèle (dérive, performance sur cas étiquetés) voit des prédictions fausses.

## Tests (Linux, Python 3.12)
```
33 passed, 1 warning in 2.41s
```

## Git
Pull request : [À REMPLIR] · Tag tp7 : [À REMPLIR] · Relecture : [À REMPLIR]

## Ce qui reste flou
[À REMPLIR]
