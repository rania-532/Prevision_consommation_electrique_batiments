# ADR 002 : règles de nettoyage et traitement des valeurs manquantes
 
**Statut** : final  
**Date** : [27/11/2026] · **Auteure** : [Rania]
**Preuves** : `notebooks/03-nettoyage.ipynb`, `notebooks/04-exploration-ml.ipynb`
 
## Contexte
 
Les 20 bâtiments retenus (voir l'ADR 001 « choix du jeu de données ») ont une électricité horaire brute sur 2 ans (17 544 heures). Une série brute contient des compteurs en panne, des zéros, des pics absurdes, des trous. Ces défauts fausseraient l'apprentissage et l'évaluation. Les auteurs de BDG2 fournissent aussi une version `cleaned`.
 
## Options considérées
 
| # | Option | Pour | Contre |
|---|---|---|---|
| A | Utiliser `electricity_cleaned.csv` tel quel | rapide | le nettoyage n'est pas le nôtre ; règles à comprendre et justifier quand même |
| B | **Nettoyer `raw` avec nos règles, valider contre `cleaned`** | nettoyage maîtrisé et documenté ; comparaison avec le travail des auteurs | plus de travail ; seuils à justifier |
| C | Ne rien nettoyer | aucun risque d'erreur de règle | modèles perturbés par des défauts évidents |
 
## Décision
 
**Option [B]**, avec les règles suivantes (seuils fixés sur les graphiques du notebook 03) :
 
| # | Règle | Seuil retenu | Justification (graphique, chiffre) | Nb de points | Alternative écartée |
|---|---|---|---|---|---|
| 1 | Valeurs négatives → NaN | < 0 | [...] | [...] | |
| 2 | Zéros consécutifs → NaN | ≥ [24] h | [...] | [...] | [12 h / 48 h] |
| 3 | Valeur figée → NaN | ≥ [6] h | [...] | [...] | |
| 4 | Aberrants (écart robuste à la médiane de la même heure et du même jour de semaine, ± 2 semaines) → NaN | K = [6] × MAD | courbe de sensibilité : [...] | [...] | [K = 4 / 10] |
| 5 | Trous courts interpolés et marqués `kwh_imputed` | ≤ [3] h | [...] | [...] | NaN seul ; valeur de la semaine passée |
| 6 | Trous longs | laissés en NaN | on n'invente pas | [...] | exclusion du bâtiment |
| 7 | Météo : variables > [40] % de NaN écartées ; trous ≤ [6] h interpolés | | [...] | | |
 
**Validation contre `cleaned`** (sans l'utiliser pour nettoyer) : nos règles retrouvent [..] % des valeurs retirées par les auteurs ; [..] % de nos retraits ne sont pas chez eux. Écarts expliqués : [...].
 
**Règles anti-fuite de données** :
- aucun seuil choisi en regardant un modèle ni la période de test (2017) ;
- aucune valeur à prédire n'est inventée dans la période de test ; les valeurs interpolées sont marquées (`kwh_imputed`) ;
- `cleaned` sert de référence, jamais d'entrée ;
- la médiane centrée sert à *marquer* des valeurs douteuses, pas à prédire.
 
**Règle d'évaluation proposée** (à valider avec la personne « évaluation ») : on exclut les lignes où `kwh` est NaN ou `kwh_imputed` est vrai, avec **les mêmes lignes pour tous les modèles**.
 
## Conséquences
 
- (+) Jeu final `data/processed/bdg2_elec_clean.parquet` documenté, avec contrat de colonnes : `timestamp`, `building_id`, `site_id`, `primaryspaceusage`, `sqm`, `kwh`, `kwh_imputed`, `kwh_raw`, météo.
- (+) Tests de contrat dans `tests/test_donnees.py`.
- (−) Seuils choisis visuellement : à reconsidérer si un nouveau site est ajouté.
- (−) Les jours fériés peuvent apparaître comme « aberrants » : [comment ils ont été traités].
- (−) Heure d'été : [constat du notebook 03].
- À la séance 3 : la logique validée est portée dans `monprojet/data.py`, les seuils dans `monprojet/config.py`.
 
## Constats pour l'équipe ML (notebook 04)
 
| Sujet | Constat | Proposition |
|---|---|---|
| Un modèle par bâtiment ou global | [...] | [...] |
| Retards autorisés (horizon J+1) | autocorrélations : [...] ; tableau des retards utilisables selon l'heure de production T | seulement ce qui est connu à T (hypothèse : 11 h) ; 168 h et 336 h toujours utilisables |
| Météo | [relation non linéaire ?] | [...] |
| Stabilité 2016 / 2017 | [...] | entraînement 2016, test 2017 |
| Contexte déduit des bâtiments | [...] | [campus / bureaux / collectivité / tertiaire] |

