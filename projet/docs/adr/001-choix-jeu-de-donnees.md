# ADR 001 : choix du jeu de données et du périmètre
 
**Statut** : final
**Date** : [27/11/2026] · **Auteure** : [Rania]
**Preuves** : `notebooks/01-reconnaissance.ipynb`, `notebooks/02-selection-batiments.ipynb`
 

## Contexte
 
Le sujet impose un composant de machine learning sur une série temporelle : prévoir la consommation électrique de bâtiments. Le jeu de données doit être **réel** et existant. Utilisateur visé (proposition) : le responsable énergie d'un parc de bâtiments tertiaires, qui consulte chaque jour la prévision horaire du lendemain, bâtiment par bâtiment. Le **contexte précis** (campus universitaire, parc de bureaux, collectivité…) n'est pas décidé à l'avance : il est déduit de la composition du site et de son profil de consommation (notebook 04, section 3 bis).
 
## Options considérées
 
| # | Option | Pour | Contre |
|---|---|---|---|
| A | **BDG2** (Building Data Genome Project 2) | réel, publié (*Scientific Data*), citable ; 2 années horaires (test chronologique) ; métadonnées et météo fournies ; très utilisé (compétition ASHRAE GEPIII) | fichiers lourds (Git LFS), nettoyage nécessaire |
| B | aucun autre examiné  | [...] | [...] |
 
Sous-décisions :
 
| Question | Options | Choix |
|---|---|---|
| Électricité `raw` ou `cleaned` | `cleaned` seul · `raw` nettoyé par nos règles · | [`raw` nettoyé par nous ; `cleaned` utilisé seulement pour comparer] |
| Un site ou plusieurs | un site · plusieurs | [un site (une météo, un fuseau, un pays de jours fériés)] |
| Nombre de bâtiments | 1 · 20 · 50+ | [20 : assez pour comparer un modèle par bâtiment et un modèle global, assez léger pour 5 personnes] |
 
## Décision
 
**Source** : https://github.com/buds-lab/building-data-genome-project-2 .
**Citation** : Miller, C. et al., *The Building Data Genome Project 2, energy meter data from the ASHRAE Great Energy Predictor III competition*, Scientific Data 7, 368 (2020), https://doi.org/10.1038/s41597-020-00712-x
**Licence** : fichier `LICENSE` du dépôt = CC BY-SA 4.0 [confirmé dans l'article : oui / non]. Obligations : citer la source, indiquer que le jeu a été filtré et transformé, partager à l'identique si redistribution.
 
**Fichiers utilisés** (`data/raw/bdg2/`, jamais modifiés) :
 
| Fichier | Rôle |
|---|---|
| `electricity.csv` | jeu à nettoyer |
| `electricity_cleaned.csv` | référence de comparaison uniquement |
| `metadata.csv` | usage, site, surface, fuseau |
| `weather.csv` | météo du site |
 
Les 7 autres compteurs (eau glacée, vapeur, gaz…) et `kaggle.csv` (unités parfois non kWh) sont écartés.
 
**Site retenu** : FOX · **raisons** (chiffres) :  · **sites écartés** : Cockatoo (NaN 8,15 %, 569 h de météo absentes), Panther (zéros 19,25 %), Lamb (météo incomplète), Rat (nuages, hétérogène), Eagle et Hog (bureaux dominants), Bear, Gator, Swan, petits sites.

**Sélection des 20 bâtiments** (entonnoir, avec les seuils retenus et le chiffre qui justifie chacun) :
 
| Étape / critère | Seuil | Justification | Nb restants |
|---|---|---|---|
| Bâtiments du site avec électricité | | | 137 |
| Usage renseigné | | 21 bâtiments sans usage dans `metadata` (dont tout le site Swan) | 137 |
| % de valeurs manquantes (raw) | ≤ 5 % | 134| [...] |
| Plus long trou | ≤  168 h | 134 | [...] |
| % de zéros | ≤ <= 5.0	 % | 128 | [...] |
| Consommation > 0 et surface connue | | | 121 |
| Usage représenté par ≥ [5] candidats | | usages trop rares pour être appris | 111 |
| **Tirage stratifié par usage** (graine 42, au moins [2] par usage) | | évite le biais « les plus propres » tout en gardant la diversité d'un campus | **20** |
 
Répartition par usage des 20 bâtiments : [...]. Liste des identifiants : voir l'annexe.
 
**Contexte retenu** (déduit des bâtiments et de leur consommation, notebook 04) : [campus universitaire / parc de bureaux / collectivité / parc tertiaire], parce que [part de chaque usage dans le kWh total ; ratios week-end/semaine, nuit/jour, fin d'année].
 
## Justification
 
[Chiffres clés tirés des notebooks 01 et 02 : formes des fichiers, tableau par site, entonnoir.]
 
## Conséquences
 
- (+) Jeu réel, citable, reproductible avec une graine fixe.
- (+) Le nettoyage devient notre travail, documenté dans l'ADR « nettoyage des données ».
- (−) Un seul site : la généralisation à d'autres climats n'est pas testée (extension possible avec un second site).
- (−) La météo est **mesurée**, pas prévue : en production on aura des prévisions.
- (−) Les identifiants de bâtiments contiennent des prénoms : pseudonymes probables, non vérifié (section 8 de l'étude, question 1).
- À la séance 3 : la liste des bâtiments et les seuils passent dans `monprojet/config.py`.
 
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
