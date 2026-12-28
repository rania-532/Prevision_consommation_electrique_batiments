# Fiche du modèle MaintAI 1.0.0

- **Modèle :** régression logistique après standardisation.
- **Données :** 5000 relevés synthétiques ; non validé sur des données réelles.
- **Usage :** aide à la priorisation de maintenance, jamais décision de sécurité seule.
- **Seuil :** 0.14 (choisi par le coût).
- **Limites :** relation linéaire, variables limitées à quatre capteurs.

```
{
  "model": {
    "accuracy": 0.86,
    "recall": 0.897,
    "precision": 0.492,
    "threshold": 0.14
  },
  "baseline": {
    "accuracy": 0.864,
    "recall": 0.0,
    "precision": 0.0
  },
  "n_train": 4000,
  "n_test": 1000
}
```
