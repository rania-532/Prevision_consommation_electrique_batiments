# ADR 001 : choix du jeu de données et du périmètre
 
**Statut** : final
**Date** : [27/11/2026] · **Auteure** : [Rania]
**Preuves** : `notebooks/01-reconnaissance.ipynb`, `notebooks/02-selection-batiments.ipynb`
 
 
## Contexte

Le sujet impose un composant de machine learning sur une série temporelle : prévoir la consommation électrique de bâtiments. Le jeu de données doit être **réel** et existant. Utilisateur visé (proposition) : le responsable énergie d'un parc de bâtiments tertiaires, qui consulte chaque jour la prévision horaire du lendemain, bâtiment par bâtiment. Le **contexte précis** (campus universitaire, parc de bureaux, collectivité…) n'est pas décidé à l'avance : il est déduit de la composition du site et de son profil de consommation (notebook 04, section 3 bis).

## Options considérées

| # | Option | Pour | Contre |
|---|---|---|---|
| A | **BDG2** (Building Data Genome Project 2) | réel, publié (*Scientific Data*), citable ; 2 années horaires (17 544 h, test chronologique) ; métadonnées et météo fournies ; très utilisé (compétition ASHRAE GEPIII) | fichiers lourds (Git LFS), nettoyage nécessaire |
| B | Aucun autre jeu retenu | gain de temps sur le cadrage | pas de comparaison avec un autre jeu de données |

Sous-décisions :

| Question | Options | Choix |
|---|---|---|
| Électricité `raw` ou `cleaned` | `cleaned` seul · `raw` nettoyé par nos règles | `raw` nettoyé par nous ; `cleaned` utilisé seulement pour comparer |
| Un site ou plusieurs | un site · plusieurs | un site (une météo, un fuseau horaire, un pays de jours fériés) |
| Nombre de bâtiments | 1 · 20 · 50+ | 20 : assez pour comparer un modèle par bâtiment et un modèle global, assez léger pour l'équipe |

## Décision

**Source** : https://github.com/buds-lab/building-data-genome-project-2
**Citation** : Miller, C. et al., *The Building Data Genome Project 2, energy meter data from the ASHRAE Great Energy Predictor III competition*, Scientific Data 7, 368 (2020), https://doi.org/10.1038/s41597-020-00712-x
**Licence** : fichier `LICENSE` du dépôt = CC BY-SA 4.0 (confirmé dans l'article). Obligations : citer la source, indiquer que le jeu a été filtré et transformé, partager à l'identique si redistribution.

**Fichiers utilisés** (`data/raw/bdg2/`, jamais modifiés) :

| Fichier | Rôle |
|---|---|
| `electricity.csv` | jeu brut (`raw`) à nettoyer |
| `electricity_cleaned.csv` | référence de comparaison uniquement |
| `metadata.csv` | usage (`primaryspaceusage`), site (`site_id`), surface (`sqm`), fuseau (`timezone`) |
| `weather.csv` | météo du site (`Fox`) |

Les 7 autres compteurs (eau glacée, vapeur, gaz…) et `kaggle.csv` sont écartés.

**Site retenu** : **Fox** (`137` bâtiments avec électricité, `12` usages, `1` fuseau `US/Mountain`, `nan_median = 0,01 %`, `zeros_median = 0,03 %`, `17 543` heures de météo sur `17 544` soit `1` heure manquante, `0,01 %` de NaN sur la température, `28,33 %` sur les nuages, `0,40 %` sur la pluie 1 h).
**Sites écartés** : Cockatoo (`nan_median = 8,15 %`, `569` h de météo absentes), Panther (`zeros_median = 19,25 %`), Lamb (`44` h de météo absentes, `100,0 %` de NaN sur la pluie 1 h), Rat (`42,74 %` de NaN sur les nuages, `93` bâtiments en `Public services`), Eagle et Hog (dominés par `Office`), Bear (`3` usages, pas de `Office`), Gator (pas d'`Education`), Swan (`19` bâtiments avec usage manquant), ainsi que les sites de moins de `100` bâtiments.

**Sélection des 20 bâtiments** (entonnoir sur `Fox`, graine `42`) :

| Étape / critère | Seuil | Justification | Nb restants |
|---|---|---|---|
| Bâtiments du site avec électricité | `site_id == "Fox"` et compteur élec | périmètre du site retenu | 137 |
| Usage renseigné | `primaryspaceusage` non nul | `0` usage vide sur `Fox` (`21` au total dans `metadata`, dont Swan) | 137 |
| Usages exclus | `[]` | aucun usage exclu a priori | 137 |
| `%` de valeurs manquantes (`raw`) | `<= 5,0 %` | écarte les séries trop incomplètes (`75 %` des bâtiments globaux sont `<= 0,95 %`) | 134 |
| Plus long trou | `<= 168 h` (7 jours) | limite les longues interruptions de mesure | 134 |
| `%` de zéros | `<= 5,0 %` | écarte les compteurs souvent à zéro (`médiane = 0,03 %` sur `Fox`) | 128 |
| Plus long plateau | `<= 168 h` (7 jours) | détecte les compteurs bloqués (valeur non nulle constante) | 121 |
| Consommation `> 0` et surface connue | moyenne `> 0` et `sqm` renseigné | série exploitable et normalisable par surface | 121 |
| Doublons écartés | corrélation `> 0,999` | évite deux colonnes quasi identiques (`0` doublon sur `Fox`) | 121 |
| Usage représenté par `>=` candidats | `>= 5` candidats | écarte les usages trop rares (`Parking` : 3, `Warehouse/storage` : 2, `Food sales and service` : 2, `Retail` : 1, `Utility` : 1, `Healthcare` : 1, `Religious worship` : 1) | 111 |
| **Tirage stratifié par usage** | graine `42`, `>= 2` par usage | diversité d'usages sans biais « les plus propres », taille adaptée à l'équipe | **20** |

Répartition par usage des 20 bâtiments : `Education` (7), `Office` (5), `Entertainment/public assembly` (3), `Lodging/residential` (3), `Public services` (2). Liste complète des identifiants : voir l'annexe.

**Contexte retenu** (déduit des bâtiments et de leur consommation, notebook 04) : 
`Contexte : campus universitaire.
Chiffres à citer : 76,4 % du kWh en enseignement, hébergement et salles ouvertes au public.
Résidences à occupation continue, avec un creux de −29 % entre Noël et janvier, et un creux en été.
29 bâtiments « College Classroom » et 27 « College Laboratory » parmi les 63 bâtiments d'enseignement de Fox.`

## Justification

L'exploration (`01-reconnaissance.ipynb`) confirme une série horaire continue de `17 544` heures (`2016-01-01 00:00` à `2017-12-31 23:00`, `731` jours de `24 h`) sur `1 578` bâtiments (`1 636` dans `metadata`) et `19` sites (`331 166` lignes météo). Bien que `metadata`, `weather` et `elec_raw` présentent une empreinte/taille différente de la référence officielle dans le contrôle d'intégrité, les fichiers sont lisibles et complets. La sélection (`02-selection-batiments.ipynb`) retient `Fox` pour sa diversité d'usages (`12` usages dont `63` bâtiments `Education`), sa complétude (`0,01 %` de NaN médian, `17 543 / 17 544` heures météo) et son entonnoir qui aboutit à `20` bâtiments stratifiés avec `SEED = 42`.

## Conséquences

- (+) Jeu réel, citable, reproductible avec une graine fixe (`42`).
- (+) Le nettoyage est maîtrisé et documenté dans l'ADR 002.
- (−) Un seul site (`Fox`) : généralisation climatique non testée.
- (−) La météo est **mesurée**, pas prévue.
- (−) Les identifiants de bâtiments contiennent des prénoms (pseudonymes probables, non vérifié).
- À la séance 3 : la liste des bâtiments et les seuils passent dans `monprojet/config.py` et `monprojet/data.py`.

## Annexe : identifiants des 20 bâtiments

 
```
building_id,site_id,primaryspaceusage,sqm
Fox_assembly_Carlos,Fox,Entertainment/public assembly,6706.9
Fox_assembly_Kathie,Fox,Entertainment/public assembly,1466.6
Fox_assembly_Lakeisha,Fox,Entertainment/public assembly,898.0
Fox_education_Andre,Fox,Education,17044.0
Fox_education_Charles,Fox,Education,909.3
Fox_education_Jaclyn,Fox,Education,6619.2
Fox_education_Kendrick,Fox,Education,1052.5
Fox_education_Lesley,Fox,Education,1555.6
Fox_education_Melinda,Fox,Education,18984.6
Fox_education_Miguelina,Fox,Education,7831.7
Fox_lodging_Helen,Fox,Lodging/residential,51394.9
Fox_lodging_Jina,Fox,Lodging/residential,9888.6
Fox_lodging_Stephen,Fox,Lodging/residential,8019.7
Fox_office_Berniece,Fox,Office,2173.2
Fox_office_Brandy,Fox,Office,3921.8
Fox_office_Margarita,Fox,Office,2187.8
Fox_office_Rowena,Fox,Office,3132.0
Fox_office_Zachary,Fox,Office,13038.5
Fox_public_Lauren,Fox,Public services,9262.4
Fox_public_Martin,Fox,Public services,32129.3
```
