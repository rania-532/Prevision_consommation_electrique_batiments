# Compte rendu · TP3 : une interface Streamlit

**Membre :** Erradha Amine · **Date :** [À REMPLIR]

## 1. Lancer Streamlit
Lancer depuis la racine du TP avec `python -m streamlit run ui/app.py` : `-m` ajoute le dossier courant au chemin d'import, donc `maintai` est trouvé. `streamlit run` seul peut donner ModuleNotFoundError.

## 2. Onglet Données
5000 relevés, taux de panne 13,6 %. Le taux de panne augmente avec la vibration.
Streamlit réexécute le script à chaque interaction ; `st.cache_data` évite de relire le CSV à chaque fois.

## 3. Onglet Prédiction
`MaintaiClient.predict` envoie le relevé avec la clé et lève `APIError` si le code n'est pas 200.
CORS n'intervient pas : la requête part du processus Python, pas du navigateur.

À VÉRIFIER à la main : bonne clé, fausse clé (401), API arrêtée.

## 4. Tests
```
28 passed, 1 warning in 1.60s
```

## 5. Compréhension
1. TP2 : le JavaScript du navigateur envoie la requête ; TP3 : le code Python de Streamlit.
2. TestClient appelle l'application en mémoire, sans Uvicorn.
3. Streamlit pour une démonstration rapide ; HTML/JS pour une interface sur mesure.

## 6. Git
Pull request : [À REMPLIR] · Tag tp3 : [À REMPLIR] · Relecture : [À REMPLIR]

## 7. Ce qui reste flou
[À REMPLIR]
