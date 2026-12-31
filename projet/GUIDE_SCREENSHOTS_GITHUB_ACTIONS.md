# Guide des captures d'écran GitHub Actions

Ce guide explique comment obtenir de vraies captures depuis le repository
GitHub. Aucune capture fictive n'est à créer.

## A. Préparation

1. Dans PowerShell, vérifier le fichier :

   ```powershell
   Test-Path .github\workflows\ci.yml
   Get-Content .github\workflows\ci.yml
   ```

2. Vérifier que le workflow contient les jobs `quality` et `docker`, et les
   étapes Ruff, pytest et Docker.
3. Envoyer les modifications :

   ```powershell
   git add .
   git commit -m "Ajoute MLflow CI et GHCR"
   git push origin main
   ```

   Pour une autre branche, remplacer `main` par son nom et ouvrir ensuite une
   pull request vers `main`.
4. Le push déclenche automatiquement le workflow `CI and container`. Une pull
   request déclenche aussi les vérifications, mais ne publie pas l'image GHCR.
5. Ouvrir le repository `rania-532/Prevision_consommation_electrique_batiments`
   sur GitHub, puis cliquer sur l'onglet **Actions**.

## B. Comprendre les checks

1. Dans **Actions**, sélectionner **CI and container** dans la colonne de
   gauche.
2. Cliquer sur la dernière exécution, identifiée par le commit ou la pull
   request.
3. Observer les jobs `Quality checks` et `Build container`.
4. Cliquer sur un job pour développer ses étapes.
5. Cliquer sur une étape pour afficher ses logs.

Terminologie :

- **Workflow** : le fichier automatisé `.github/workflows/ci.yml`.
- **Run** : une exécution du workflow déclenchée par un push ou une pull request.
- **Job** : un groupe d'étapes exécuté sur une machine GitHub, ici `quality` ou
  `docker`.
- **Step** : une action précise d'un job, par exemple `Ruff` ou `Pytest`.
- **Check** : le résultat vérifiable associé au commit ou à la pull request.

## C. Captures à prendre

### Capture 1 — Vue générale du workflow

- Page : **Actions > CI and container**.
- Ouvrir : la dernière exécution dans la liste.
- Visible : nom `CI and container`, commit, branche, date et statut général.
- Nom conseillé : `docs/screenshots/github-actions/01_workflow_overview.png`.

### Capture 2 — Résultat des jobs

- Page : détail de la dernière exécution.
- Visible : `Quality checks` et `Build container`, avec leur statut.
- Nom conseillé : `docs/screenshots/github-actions/02_jobs_status.png`.

### Capture 3 — Qualité du code

- Page : ouvrir le job **Quality checks**.
- Visible : étapes `Install dependencies` et `Ruff`, avec le signe vert de
  réussite et, si possible, les logs de `ruff check .`.
- Nom conseillé : `docs/screenshots/github-actions/03_quality_checks.png`.

### Capture 4 — Tests

- Page : dans **Quality checks**, ouvrir l'étape **Pytest**.
- Visible : étape réussie et sortie pytest indiquant le nombre de tests passés,
  ou le détail de l'erreur si elle a échoué.
- Nom conseillé : `docs/screenshots/github-actions/04_pytest_results.png`.

### Capture 5 — Publication GHCR

- Page : détail d'un run déclenché par un push sur `main`.
- Ouvrir : job **Build container**.
- Visible : `Log in to GHCR`, `Docker metadata` et `Build and publish image`.
  Sur une pull request, la publication est volontairement désactivée ; prendre
  cette capture après le push sur `main`.
- Nom conseillé : `docs/screenshots/github-actions/05_ghcr_publish.png`.
- Vérification complémentaire : ouvrir l'onglet **Packages** du repository ou du
  profil GitHub et sélectionner l'image. Les tags `latest` et `sha-...` doivent
  être visibles après une publication réussie.

## D. Comprendre les statuts

- **Success / Passed** : coche verte ; toutes les étapes obligatoires ont réussi.
- **Failure** : croix rouge ; ouvrir le job puis l'étape rouge et lire ses logs.
- **In progress** : icône jaune ou animation ; attendre la fin du run.
- **Skipped** : étape ignorée parce que sa condition n'est pas satisfaite. Par
  exemple, la connexion GHCR et la publication sont ignorées sur une pull request.

En cas d'échec, noter le job, l'étape et le premier message d'erreur. Reproduire
localement la commande affichée, par exemple `ruff check .` ou `python -m pytest -q`.
Ne pas modifier arbitrairement un modèle ou un test pour obtenir une coche verte.
Corriger uniquement une configuration CI réellement incorrecte, ou documenter
une dépendance manquante. Pour un problème Docker, vérifier le Dockerfile et le
contexte de build ; pour GHCR, vérifier les permissions `packages: write` et les
paramètres Actions du repository.

## E. Organisation locale

Créer le dossier :

```powershell
New-Item -ItemType Directory -Force docs\screenshots\github-actions
```

Enregistrer les captures avec ces noms :

```text
docs/screenshots/github-actions/01_workflow_overview.png
docs/screenshots/github-actions/02_jobs_status.png
docs/screenshots/github-actions/03_quality_checks.png
docs/screenshots/github-actions/04_pytest_results.png
docs/screenshots/github-actions/05_ghcr_publish.png
```

Ne prendre la capture 5 qu'après une publication réelle sur `main`. Les runs de
pull request construisent l'image mais ne l'envoient pas au registre.

