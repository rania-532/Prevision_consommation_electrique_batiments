# ADR 002 : règles de nettoyage et traitement des valeurs manquantes
 
**Statut** : final  
**Date** : 27/11/2026 · **Auteure** : Rania  
**Preuves** : `notebooks/03-nettoyage.ipynb`, `notebooks/04-exploration-ml.ipynb`
 
## Contexte
 
Les 20 bâtiments retenus sur le site Fox (voir l'ADR 001 « choix du jeu de données ») ont une électricité horaire brute sur 2 ans (17 544 heures, soit 24 h × 731 jours). Une série brute contient des compteurs en panne, des zéros, des pics absurdes, des trous. Ces défauts fausseraient l'apprentissage et l'évaluation. Les auteurs de BDG2 fournissent aussi une version `cleaned`.
 
## Options considérées
 
| # | Option | Pour | Contre |
|---|---|---|---|
| A | Utiliser `electricity_cleaned.csv` tel quel | rapide | le nettoyage n'est pas le nôtre ; règles à comprendre et justifier quand même |
| B | **Nettoyer `raw` avec nos règles, valider contre `cleaned`** | nettoyage maîtrisé et documenté ; comparaison avec le travail des auteurs | plus de travail ; seuils à justifier |
| C | Ne rien nettoyer | aucun risque d'erreur de règle | modèles perturbés par des défauts évidents |
 
## Décision
 
**Option B**, avec les règles suivantes (seuils fixés dans le notebook 03) :
 
| # | Règle | Seuil retenu | Justification (graphique, chiffre) | Nb de points | Alternative écartée |
|---|---|---|---|---|---|
| 1 | Valeurs négatives → NaN | < 0 | Aucune valeur négative détectée sur les 20 bâtiments du site Fox (`min` négatif = 0 sur tous les bâtiments) | 0 | — |
| 2 | Zéros consécutifs → NaN | ≥ 1 h | 60 séries de zéros au total ; 295 heures à zéro sur 295 retirées par les auteurs de BDG2 pour ces 20 bâtiments | 295 | ≥ 24 h (ne retirerait que 2 séries : 25–48 h et 49–168 h) |
| 3 | Valeur figée → NaN | ≥ 24 h (exempté si < 100 valeurs distinctes) | Sensibilité testée sur 6, 12, 24, 48, 72 h : 94 points détectés de 6 h à 72 h (0 à 168 h) ; `Fox_office_Margarita` le plus touché (94 h, valeur 25.56 répétée 94 fois) ; 0 bâtiment à faible résolution (< 100 valeurs distinctes) | 94 | ≥ 6 h, ≥ 12 h, ≥ 48 h, ≥ 72 h |
| 4 | Aberrants (écart robuste à la médiane de la même heure et du même jour de semaine, ± 2 semaines) → NaN | K = 15 × MAD (`RETIRER_ABERRANTS = False`) | Courbe de sensibilité de K = 3 (53 310 pts) à K = 20 (1 313 pts) ; à K = 15 : 2 625 pts signalés (0 retiré par les auteurs). Non retirés pour ne pas effacer de vrais pics d'usage | 2 625 (0 retiré) | K = 4 (36 946 pts), K = 10 (6 824 pts), ou retrait effectif |
| 5 | Trous courts interpolés et marqués `kwh_imputed` | ≤ 3 h | Interpolation temporelle (`limit_area="inside"`) limitée aux trous courts pour préserver les séries tout en traçant l'imputation | 400 | NaN seul ; valeur de la semaine passée |
| 6 | Trous longs | laissés en NaN | On n'invente pas de longues séries manquantes ; 422 NaN restants au total (0,12 % de moyenne, max 1,49 % sur `Fox_office_Margarita`, plus long trou final 103 h) | 422 (NaN finaux) | exclusion du bâtiment (0 bâtiment > 5 % de NaN final) |
| 7 | Météo : variables > 40 % de NaN écartées ; trous ≤ 6 h interpolés | > 40 % NaN écarté ; ≤ 6 h interpolé (`windDirection` non interpolé) | `precipDepth6HR` écartée (> 40 % de NaN) ; 7 variables conservées ; 4 964 valeurs interpolées (`airTemperature`, `dewTemperature`, `windSpeed` à 0,00 % de NaN final ; `windDirection` à 6,93 % car variable circulaire) | 4 964 interpolés | interpolation de `windDirection` |
 
**Validation contre `cleaned`** (sans l'utiliser pour nettoyer) : nos règles retrouvent **100 %** (`rappel = 1.00`) des 295 valeurs retirées par les auteurs (`REF.isna() & X.notna()`) ; **24,16 %** (`94 / 389`) de nos retraits (`nous` = 389 points : 295 zéros longs + 94 figés) ne sont pas retirés chez eux (`part_en_plus` dans le tableau de comparaison incluait `aberrant` avec `K` de 4 à 10, alors qu'avec `RETIRER_ABERRANTS = False` seuls 94 points figés s'ajoutent aux 295 zéros). Écarts expliqués : les auteurs n'ont pas retiré les 94 points figés détectés sur `Fox_office_Margarita`, et nous n'avons pas retiré les 2 625 points aberrants à K = 15 qu'ils n'ont pas retirés non plus.
 
**Règles anti-fuite de données** :
- aucun seuil choisi en regardant un modèle ni la période de test (2017) ;
- aucune valeur à prédire n'est inventée dans la période de test ; les valeurs interpolées sont marquées (`kwh_imputed`) ;
- `cleaned` sert de référence, jamais d'entrée ;
- la médiane centrée sert à *marquer* des valeurs douteuses, pas à prédire.
 
**Règle d'évaluation proposée** : on exclut les lignes où `kwh` est NaN ou `kwh_imputed` est vrai (`valides = df["kwh"].notna() & ~df["kwh_imputed"]`, soit 98,28 % à 99,91 % selon le bâtiment), avec **les mêmes lignes pour tous les modèles**.
 
## Conséquences
 
- (+) Jeu final `data/processed/bdg2_elec_clean.parquet` documenté (350 880 lignes, 20 bâtiments, ~4,3 Mo), avec colonnes : `timestamp`, `building_id`, `kwh`, `kwh_imputed`, `kwh_raw`, `site_id`, `primaryspaceusage`, `sqm`, et variables météo (`airTemperature`, `cloudCoverage`, `dewTemperature`, `precipDepth1HR`, `seaLvlPressure`, `windDirection`, `windSpeed`).
- (+) Tests de contrat dans `tests/test_nettoyage.py`.
- (−) Seuils choisis sur le site Fox : à reconsidérer si un nouveau site est ajouté.
- (−) Les jours fériés peuvent apparaître comme « aberrants » : Les aberrants sont détectés à K = 15 (2 625 points), mais pas retirés (RETIRER_ABERRANTS = False).
Les jours fériés ne sont donc pas supprimés.
Les points signalés se concentrent sur Fox_assembly_Kathie et Fox_assembly_Carlos et correspondent à de vrais pics d'événements : c'est notre « cas où une règle se trompe ».
Les jours fériés sont traités côté modèle par la variable ferie (calendrier fédéral américain, rôle 2).
- (−) Heure d'été : L'index est continu : 731 jours de 24 h, sans saut ni doublon.
Les profils d'été et d'hiver ont la même forme, sans décalage d'une heure.
Les données sont donc en heure locale sans heure d'été, et aucune correction n'est nécessaire.

- À la séance 3 : la logique validée est portée dans `data.py`, les seuils dans `config.py`.
 
## Constats pour l'équipe ML (notebook 04)
 
| Sujet | Constat | Proposition |
|---|---|---|
| Un modèle par bâtiment ou global | 20 bâtiments répartis sur 5 usages (`Education` : 7 bâtiments et 47,63 % du kWh ; `Lodging/residential` : 3 et 23,13 % ; `Public services` : 2 et 12,23 % ; `Office` : 5 et 11,35 % ; `Entertainment/public assembly` : 3 et 5,65 %) ; profils horaires normalisés groupables en familles (KMeans k=3) | Comparer approche globale (avec usage / surface `kwh_m2` / profil) et par bâtiment ou par famille d'usage |
| Retards autorisés (horizon J+1) | Autocorrélation moyenne : 0,93 à 1 h, 0,77 à 24 h, 0,63 à 48 h, 0,78 à 168 h, 0,73 à 336 h ; à `HEURE_PRODUCTION = 11`, un retard de 24 h couvre 11 h sur 24 du lendemain, et les retards ≥ 48 h (dont 168 h et 336 h) couvrent les 24 h | N'utiliser que les retards disponibles à l'heure de production (`L >= 25 + heure_cible - HEURE_PRODUCTION`) ; 168 h et 336 h toujours utilisables |
| Météo | Corrélations `kwh_m2` vs `airTemperature` modérées à faibles et variables selon l'usage (Spearman de 0,01 sur `Lodging/residential` à 0,18 sur `Office` ; Pearson jusqu'à 0,22 sur `Entertainment/public assembly`), avec courbes non linéaires par classes de 5 °C | Inclure `airTemperature` et variables météo retenues avec modèles capables de capturer des non-linéarités |
| Stabilité 2016 / 2017 | Ratio moyen 2017 / 2016 = 1,03 (médiane 1,00, min 0,80, max 1,33) ; 3 bâtiments dépassent 1,25 : `Fox_assembly_Lakeisha` (1,33), `Fox_office_Berniece` (1,29), `Fox_education_Kendrick` (1,26) | Entraînement sur 2016, test sur 2017 ; surveiller ces 3 bâtiments à fort changement de niveau |
| Contexte déduit des bâtiments | Jeu composé de bâtiments d'un même site (`Fox`) couvrant éducation, résidentiel/hébergement, services publics, bureaux et lieux de rassemblement/loisirs | Prendre en compte l'hétérogénéité des usages et des surfaces (`sqm`) |