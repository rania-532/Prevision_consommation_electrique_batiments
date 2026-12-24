# Étude de conception — Application intelligente de prévision de la consommation électrique d'un bâtiment

**Groupe :** 4  
**Version :** 2.0 — Alignée notebooks 02 à 04 et ADR 002  
**Date :** 27/11/2026

## 1. Contexte et utilisateurs

### 1.1 Contexte

La consommation électrique représente un enjeu important pour les bâtiments tertiaires, notamment en matière de coûts énergétiques et d'efficacité énergétique.

Ce projet consiste à développer une application intelligente capable de prévoir la consommation électrique future d'un bâtiment à partir de ses données historiques. L'application permettra de visualiser les consommations passées et les prévisions afin d'aider l'utilisateur à mieux anticiper ses besoins énergétiques.

### 1.2 Utilisateur cible

L'utilisateur principal est le responsable énergétique du bâtiment. Il pourra consulter l'historique de consommation, visualiser les prévisions et identifier les périodes de consommation élevée.

## 2. Problématique et objectifs

### 2.1 Problématique

Comment exploiter les données historiques de consommation électrique d'un bâtiment pour prévoir sa consommation future et faciliter la prise de décision énergétique ?

### 2.2 Objectif principal

Développer une application basée sur le machine learning permettant de prévoir la consommation électrique d'un bâtiment et de présenter les résultats dans une interface interactive.

### 2.3 Objectifs spécifiques

- Collecter, nettoyer et préparer les données de consommation électrique et météo.
- Analyser les tendances, la saisonnalité, l'autocorrélation et la stabilité interannuelle.
- Entraîner et comparer plusieurs modèles de prévision.
- Évaluer les performances des modèles sur les données non interpolées.
- Intégrer le modèle retenu dans une application Streamlit.
- Visualiser les données historiques et les consommations prévues.

### 2.4 Fonctionnalités prévues

- Consultation des données historiques.
- Visualisation de la consommation sous forme de graphiques.
- Sélection de l'horizon de prévision selon les capacités du modèle et l'heure de production.
- Affichage des consommations prévues.
- Comparaison entre les valeurs prévues et les valeurs réelles lorsque celles-ci sont disponibles.

## 3. Approche de résolution

| Sous-problème | Approche retenue | Objectif |
|---|---|---|
| Préparation des données | Règles de nettoyage documentées (ADR 002) avec pandas et numpy | Obtenir des données fiables et traçables (`kwh_imputed`) |
| Analyse des consommations | Statistiques, autocorrélation et visualisations | Identifier profils horaires, saisonnalité et écarts 2016–2017 |
| Prévision de la consommation | Machine learning avec scikit-learn | Apprendre les comportements de consommation |
| Évaluation des modèles | MAE et RMSE sur lignes non interpolées | Comparer les performances équitablement |
| Interface utilisateur | Streamlit | Présenter les données et les prévisions |
| Tests | pytest | Vérifier les fonctions de nettoyage et contrats de données |
| Questions sur l'efficacité énergétique | Assistant RAG local (ADR 007 à 011) | Répondre à partir de documents choisis, avec les sources |

Une méthode de référence simple (baseline) sera comparée aux modèles de machine learning afin de vérifier que leur complexité apporte une amélioration réelle.

## 4. Données

### 4.1 Source et périmètre retenus

Le jeu de données utilisé est le **Building Data Genome Project 2 (BDG2)** :
- Source : https://github.com/buds-lab/building-data-genome-project-2
- Publication scientifique : https://doi.org/10.1038/s41597-020-00712-x

Suite aux notebooks 02 à 04 et à l'ADR 002, le périmètre retenu est le site **Fox** et **20 bâtiments** (`SEED = 42`) sur **17 544 heures** (2016–2017, 24 h × 731 jours), répartis sur 5 usages (`Education`, `Lodging/residential`, `Public services`, `Office`, `Entertainment/public assembly`).

### 4.2 Variables du jeu préparé

Le jeu final (`data/processed/bdg2_elec_clean.parquet`, 350 880 lignes) contient :
- `timestamp`, `building_id`, `site_id`, `primaryspaceusage`, `sqm` ;
- `kwh` (nettoyée), `kwh_raw` (brute), `kwh_imputed` (booléen indiquant une interpolation) ;
- Variables météo filtrées et nettoyées sur le site `Fox` (`airTemperature`, `cloudCoverage`, `dewTemperature`, `precipDepth1HR`, `seaLvlPressure`, `windDirection`, `windSpeed` ; `precipDepth6HR` écartée car > 40 % de NaN).

### 4.3 Préparation des données

Les opérations appliquées (détails dans l'ADR 002) comprennent :
- Le chargement ciblé des bâtiments retenus et la vérification de l'index horaire continu.
- Le masquage des valeurs négatives (`< 0`), des zéros (`>= 1 h`) et des plateaux non nuls figés (`>= 24 h`, hors compteurs à faible résolution `< 100` valeurs distinctes).
- La détection informative des aberrants (`K = 15 × MAD`), sans suppression par défaut (`RETIRER_ABERRANTS = False`) afin de ne pas effacer de vrais pics.
- L'interpolation temporelle limitée aux petits trous (`<= 3 h` pour l'électricité ; `<= 6 h` pour la météo hors `windDirection`, variable circulaire) avec marquage `kwh_imputed`.
- L'export vers `data/processed/bdg2_elec_clean.parquet`, en conservant les données brutes intouchées dans `data/raw/bdg2`.

### 4.4 Corpus de l'assistant

Le corpus compte sept documents courts en Markdown : deux fiches officielles françaises, deux pages du ministère américain de l'énergie et trois textes de l'équipe, dont un document interne fictif. Chaque document porte un niveau d'accès (`public` ou `interne`). Les sources et les licences sont dans `docs/sources-corpus.md` (ADR 007).

## 5. Modélisation et critères d'évaluation

### 5.1 Modèles envisagés

Les approches suivantes seront étudiées :
- **Baseline :** utilisation d'une consommation historique comparable disponible à l'heure de production.
- **Régression Ridge :** modèle de régression linéaire régularisée.
- **Random Forest :** modèle basé sur un ensemble d'arbres de décision.
- **Gradient Boosting :** modèle d'ensemble pour capturer les relations non linéaires (notamment météo et profils horaires).

### 5.2 Métriques et règle d'évaluation

- **MAE (Mean Absolute Error)** et **RMSE (Root Mean Squared Error)**.
- Règle d'évaluation : exclusion des lignes où `kwh` est `NaN` ou `kwh_imputed` est `True`, sur **les mêmes lignes pour tous les modèles**.

### 5.3 Stratégie de validation et disponibilité des retards

- Séparation chronologique : entraînement sur **2016**, test sur **2017** (aucun seuil ni prédiction ajusté sur 2017).
- Pour l'horizon J+1 à l'heure de production `HEURE_PRODUCTION = 11`, un retard de `L` heures n'est utilisable que s'il est connu à l'instant de production (`L >= 25 + heure_cible - HEURE_PRODUCTION`) ; les retards de `168 h` et `336 h` restent disponibles sur toutes les heures.
- Vigilance particulière sur les bâtiments présentant un fort écart de niveau entre 2017 et 2016 (`Fox_assembly_Lakeisha`, `Fox_education_Kendrick`, `Fox_office_Berniece`).

### 5.4 Évaluation de l'assistant

L'assistant est évalué séparément de la prévision, avec trois mesures : rappel au rang 4 (cible 0,80), taux de refus des questions hors corpus (cible 0,75) et nombre de fuites du document interne lors d'attaques (cible 0). Les résultats sont dans l'ADR 011.

## 6. Architecture de l'application

L'application est organisée en composants modulaires :

1. **Configuration :** chemins et paramètres centralisés dans `monprojet/config.py`.
2. **Gestion des données :** nettoyage, assemblage et fonctions utilitaires dans `monprojet/data.py`.
3. **Entraînement :** entraînement et évaluation des modèles dans `train.py`.
4. **Stockage du modèle :** sauvegarde des modèles dans `models/`.
5. **Prédiction :** chargement du modèle et génération des prévisions dans `predict.py`.
6. **Interface :** visualisation interactive dans `ui/` avec Streamlit.
7. **Assistant :** index, recherche, réponse et évaluation dans `monprojet/rag/`, documents dans `corpus/`.
8. **Sécurité :** clés d'API et rôles dans `monprojet/api/security.py`.
9. **Tests :** tests unitaires et d'intégration dans `tests/` (dont `tests/test_nettoyage.py`).

### Flux de fonctionnement

Données brutes (`data/raw/bdg2`) → Nettoyage et préparation (`monprojet/data.py` → `data/processed/bdg2_elec_clean.parquet`) → Entraînement et évaluation → Modèle sauvegardé → Prédiction → Interface Streamlit.

Pour l'assistant : question et clé → rôle → recherche dans les seuls documents autorisés → refus si rien n'est assez proche → modèle de langage local → réponse avec ses sources.

## 7. Choix technologiques

| Besoin | Technologie | Utilisation |
|---|---|---|
| Langage | Python | Développement général |
| Manipulation des données | pandas, numpy | Chargement, nettoyage et transformation |
| Machine learning | scikit-learn | Entraînement et évaluation |
| Sauvegarde des modèles | joblib | Sérialisation du modèle |
| Interface utilisateur | Streamlit | Application interactive |
| Visualisation | Matplotlib ou Plotly | Graphiques de consommation |
| Modèles de langage | Ollama (`qwen3-embedding:0.6b`, `qwen2.5:1.5b`) | Recherche et réponse de l'assistant, en local |
| Tests | pytest | Tests unitaires et d'intégration |
| Gestion des versions | Git et GitHub | Collaboration et suivi du code |
| Conteneurisation | Docker et Docker Compose | Exécution reproductible |
| Intégration continue | GitHub Actions | Automatisation des tests |

Les versions précises des dépendances seront définies dans `requirements.txt`.

## 8. Risques et considérations

| Risque | Conséquence possible | Mesure prévue |
|---|---|---|
| Données manquantes ou incorrectes | Prévisions moins fiables | Contrôle, masquage et marquage `kwh_imputed` |
| Historique insuffisant ou dérive interannuelle | Difficulté à apprendre ou écarts 2016–2017 | Séparation chronologique 2016 / 2017 et suivi des bâtiments atypiques |
| Fuite de données ou usage de retards indisponibles | Biais d'évaluation ou prévision impossible en production | Respect strict de la disponibilité des retards à l'heure de production et exclusion des points interpolés à l'évaluation |
| Pics difficiles à prévoir | Erreurs importantes pendant les périodes critiques | Conservation des aberrants au nettoyage et analyse ciblée des erreurs |
| Différences entre bâtiments | Performances variables selon usage et surface | Prise en compte de `primaryspaceusage`, `sqm` et comparaison globale / par profil |
| Réponse inventée par l'assistant | Décision fondée sur une information fausse | Réponse limitée aux extraits, refus sous un seuil, sources affichées |
| Injection de consignes ou accès à un document interne | Fuite d'information | Filtre par rôle avant la recherche, clés d'API, tests d'attaque (ADR 010) |
| Mauvaise utilisation des prévisions | Décisions énergétiques inadaptées | Affichage clair des limites et rôle d'aide à la décision |

Le système constitue une aide à la décision. Il ne commande pas automatiquement les équipements électriques du bâtiment.

Les données utilisées seront vérifiées afin de limiter l'exposition d'informations sensibles. Aucune donnée ne sera envoyée à un service externe sans nécessité et décision explicite.

## 9. Limites et périmètre du projet

### 9.1 Périmètre

Le projet comprend la préparation des données, l'analyse exploratoire, le développement et l'évaluation d'un modèle de prévision, la création d'une interface Streamlit ainsi que les tests et le déploiement.

### 9.2 Limites

- Les seuils de nettoyage ont été calibrés sur le site Fox : ils devront être revus si d'autres sites sont ajoutés.
- La généralisation à d'autres bâtiments devra être évaluée séparément.
- Les prévisions météorologiques futures ne pourront être utilisées que si elles sont disponibles au moment de la prédiction.
- Le système fournit des prévisions et ne réalise pas de pilotage automatique.
- Les résultats ne garantissent pas une prédiction exacte de la consommation future.
- L'assistant ne connaît que son petit corpus. Il peut se tromper : la source doit être vérifiée, surtout pour une obligation réglementaire.

Les extensions éventuelles, comme les alertes avancées ou les recommandations d'efficacité énergétique, seront envisagées après la réalisation du périmètre principal.

## Conclusion

Ce projet vise à concevoir une application intelligente permettant d'anticiper la consommation électrique d'un bâtiment grâce au machine learning. L'alignement entre les notebooks d'exploration, les règles de nettoyage documentées (ADR 002) et les modules `config.py` / `data.py` pose une base reproductible et testable pour la modélisation et l'interface Streamlit.