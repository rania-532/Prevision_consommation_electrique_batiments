# Rapport LaTeX — guide débutante

Ce dossier contient la V1 du rapport académique. `main.tex` est le fichier principal, les chapitres sont dans `chapters/`, les références dans `references.bib` et les futures images dans `figures/`.

## LaTeX en quelques mots

LaTeX est un système de composition : on écrit le contenu et sa structure dans des fichiers texte, puis un moteur produit le PDF. `main.tex` charge les packages, définit la mise en page et inclut les chapitres avec `\include{chapters/...}`. Les commandes `\chapter`, `\section`, `\caption`, `\label` produisent automatiquement la numérotation, la table des matières et la liste des figures.

## Installation sous Windows

Installez MiKTeX depuis <https://miktex.org/download>, Visual Studio Code depuis <https://code.visualstudio.com/>, puis l'extension **LaTeX Workshop** (James Yu) dans VS Code. Pendant l'installation de MiKTeX, autorisez l'installation automatique des packages manquants. Redémarrez VS Code après installation.

Ouvrez ensuite le dossier `rapport_latex`, ou le dossier `projet` puis le sous-dossier `rapport_latex`.

## Compilation

Dans PowerShell, depuis le dossier `rapport_latex` :

```powershell
cd "C:\chemin\vers\projet\rapport_latex"
tectonic main.tex
```

Avec MiKTeX, utilisez :

```powershell
cd "C:\chemin\vers\projet\rapport_latex"
pdflatex main.tex
pdflatex main.tex
```

La deuxième compilation met à jour les numéros de pages, la table des matières et les renvois. Le PDF se trouve dans `rapport_latex/main.pdf`. Dans VS Code, ouvrez `main.tex`, puis cliquez sur l'icône de compilation de LaTeX Workshop ou utilisez `Ctrl+Alt+B`.

## Modifier le rapport

Ouvrez le fichier voulu dans `chapters/`, par exemple `chapters/resultats.tex`, modifiez le texte puis recompilez `main.tex`. Pour ajouter une section :

```latex
\section{Nouveau titre}
Votre texte ici.
```

Pour ajouter un chapitre, créez `chapters/nouveau_chapitre.tex`, puis ajoutez `\include{chapters/nouveau_chapitre}` dans `main.tex`.

## Ajouter ou remplacer une image

Placez une image PNG, JPG ou PDF dans `figures/` et utilisez :

```latex
\begin{figure}[H]
  \centering
  \includegraphics[width=0.9\textwidth]{figures/ma_capture.png}
  \caption{Titre de la figure}
  \label{fig:ma_capture}
\end{figure}
```

Les cadres `\placeholderfigure{Titre}{Description}` compilent sans image. Pour les remplacer, supprimez la commande placeholder et insérez le bloc `figure` ci-dessus. Ne mettez pas de fausses captures.

## Table des matières et références

Relancez la compilation deux fois après avoir ajouté ou déplacé des sections. Ajoutez une entrée BibTeX dans `references.bib`, puis citez-la avec `\cite{miller2020bdg2}`. La bibliographie est générée par `\bibliography{references}`.

## Erreurs courantes

- **Commande inconnue** : vérifiez l'orthographe et le package requis.
- **Accents incorrects** : conservez UTF-8 et les packages `inputenc`/`fontenc`.
- **Renvoi `??`** : compilez une deuxième fois.
- **Image introuvable** : vérifiez le chemin relatif depuis `rapport_latex`.
- **Package manquant** : autorisez MiKTeX à l'installer, puis relancez.
- **PDF verrouillé** : fermez l'aperçu PDF.
- **Caractère spécial** : échappez `%`, `_`, `&`, `#` et `$` avec `\` (par exemple `\%` et `\_`).

## Checklist finale

Compilez depuis `rapport_latex`, ouvrez `main.pdf`, vérifiez la couverture, la table des matières, les tableaux, les placeholders, les références et le nombre de pages. Ajoutez l'année universitaire, les captures réelles et les résultats complémentaires. Le RAG et la sécurité ne doivent être déplacés dans les fonctionnalités réalisées qu'après leur implémentation et leur vérification.
