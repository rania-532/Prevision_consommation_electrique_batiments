# ADR 003 : variables de calendrier, retards et découpage chronologique
 
**Statut** : final
**Date** : 06/12/2026 · **Auteur(e)** : Rania
**Preuves** : `notebooks/04-exploration-ml.ipynb` (sections 2 à 4), `tests/test_features.py`
 
## Contexte
 
Le modèle prévoit la consommation horaire du lendemain (J+1) pour chaque bâtiment. La prévision est produite à `HEURE_PRODUCTION = 11` h le jour J : toute variable utilisée doit être connue à ce moment-là. Utiliser une valeur plus récente donnerait de bons scores en évaluation mais une prévision impossible à produire en réel (fuite de données). L'heure de 11 h est une **hypothèse de travail** (le gestionnaire consulte la prévision en début de journée), pas une norme.
 
## Options considérées
 
| Question | Options | Choix |
|---|---|---|
| Retards de consommation | tous les retards dès 1 h · seulement ≥ 24 h · 24, 48, 168, 336 h avec disponibilité vérifiée | 24, 48, 168, 336 h, chacun mis à NaN s'il n'est pas connu à 11 h |
| Calendrier | heure seule · heure, jour, mois · + week-end et jours fériés | heure, jour de semaine, mois, week-end, jour férié |
| Jours fériés | aucun · calendrier fédéral américain · liste manuelle | calendrier fédéral américain (`USFederalHolidayCalendar`) : le site Fox est aux États-Unis |
| Météo du jour prévu | absente · mesurée · prévue | **mesurée** (BDG2 ne fournit pas de prévisions), comparée avec et sans météo |
| Découpage | aléatoire · chronologique simple · chronologique avec validation | chronologique avec validation (voir ci-dessous) |
 
## Décision
 
**Disponibilité des retards.** On suppose que le dernier relevé connu à 11 h est celui de 10 h. Pour l'heure cible `h` de J+1, un retard `L` est utilisable si `L >= 25 + h - 11`, c'est-à-dire `h <= L - 14`.
 
| Retard | Heures cibles où il est connu | Autocorrélation moyenne (notebook 04) |
|---|---|---|
| `lag_24` | 0 à 10 (11 heures sur 24) | 0,77 |
| `lag_48` | 0 à 23 | 0,63 |
| `lag_168` | 0 à 23 | 0,78 |
| `lag_336` | 0 à 23 | 0,73 |
 
Hors disponibilité, `lag_24` vaut NaN. Les modèles qui n'acceptent pas les NaN n'utilisent que `lag_48`, `lag_168` et `lag_336`.
 
**Variables.** `heure`, `jour_sem`, `mois`, `weekend`, `ferie`, `sqm`, `building_id`, les retards et, en option, les 7 variables météo conservées par l'ADR 002.
 
**Lignes utilisées.** On garde les lignes dont `kwh` est présent et non interpolé (`kwh_imputed` faux) et dont `lag_48`, `lag_168` et `lag_336` sont présents (`masque_lignes_communes`). Ce sont les mêmes lignes pour tous les modèles et pour les baselines.
 
**Découpage.** Entraînement : 1er janvier au 30 septembre 2016. Validation : 1er octobre au 31 décembre 2016. Test : 2017. Tous les choix (variables, hyperparamètres, seuil) se font sur la validation. Le test 2017 n'est évalué qu'une fois, à la fin. Le modèle final est entraîné sur 2016 entier.
 
## Justification
 
- Le rythme hebdomadaire (168 h) est aussi informatif que le rythme journalier (autocorrélations 0,78 et 0,77) et il est connu pour les 24 heures cibles : c'est la base des baselines et des modèles (notebook 04, section 2).
- Le retard de 24 h est utile le matin mais inconnu l'après-midi du lendemain : on le garde seulement là où il est connu.
- Le profil journalier, le week-end (75 % de la semaine pour les bureaux, 77 % pour les salles ouvertes au public) et la saison (Education plus haute en été) justifient `heure`, `jour_sem`, `mois` et `weekend`.
- La corrélation avec la température est faible (Spearman de 0,01 à 0,18 selon l'usage) mais la courbe est en U : on teste la météo avec un modèle capable de non-linéarité, avec et sans.
- Un découpage aléatoire mettrait la ligne de 14 h d'un jour dans l'entraînement et celle de 15 h du même jour dans le test. Le découpage chronologique reproduit l'usage réel.
 
## Conséquences
 
- (+) Pas de fuite : `tests/test_features.py` vérifie qu'un retard est bien la valeur du passé, que `lag_24` est absent après 10 h et que entraînement, validation et test ne se chevauchent pas.
- (+) Règles centralisées dans `monprojet/config.py` (`HEURE_PRODUCTION`, `RETARDS`, `DATE_VALIDATION`, `DATE_TEST`).
- (−) **La météo est mesurée, pas prévue** : le modèle avec météo suppose une prévision météo parfaite, son score est optimiste.
- (−) La validation ne couvre qu'octobre à décembre : une seule saison, peu représentative de l'été.
- (−) Les 14 premiers jours de 2016 n'ont pas `lag_336` : ces lignes sont exclues.
- (−) L'heure de production de 11 h est une hypothèse ; si elle change, seul `HEURE_PRODUCTION` est à modifier.
- (−) Jours fériés américains uniquement ; les vacances universitaires ne sont pas modélisées explicitement.
