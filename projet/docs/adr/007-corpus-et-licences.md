# ADR 007 : corpus de l'assistant et licences

**Statut** : accepté

**Date** : 24/12/2026 · **Auteur(e)** : Ayman Mahboub

**Preuves** : `corpus/`, `docs/sources-corpus.md`

## Contexte

L'assistant doit répondre sur l'efficacité énergétique des bâtiments à partir de documents fiables. Le dépôt est partagé : un document n'y entre que si sa réutilisation est autorisée.

## Options considérées

| # | Option | Pour | Contre |
|---|---|---|---|
| A | Tous les guides trouvés en ligne | corpus riche | licences floues, fichiers lourds |
| B | **Petit corpus vérifié, un registre des sources** | licences claires, relecture possible | peu de sujets couverts |
| C | Textes écrits par l'équipe seulement | aucun problème de droits | faible autorité |

## Décision

Option B : deux fiches d'Entreprendre Service Public (etalab-2.0), deux pages du ministère américain de l'énergie (domaine public) et trois textes de l'équipe. Chaque fichier commence par un en-tête `acces` et `source`. Sans en-tête, le document est traité comme interne.

Le guide BACS de janvier 2026 reste hors de Git, car les mentions de son site se contredisent. L'équipe en résume les dates dans `gtb_echeances.md` et donne le lien. La fiche F38102 indique encore 2027 pour les systèmes de 70 à 290 kW, contre 2030 dans le guide plus récent : cette partie de la fiche est retirée.

## Conséquences

- (+) Chaque réponse renvoie à une source identifiée et réutilisable.
- (+) Le corpus fait moins de 100 Ko et tient dans Git.
- (−) Deux documents sont en anglais.
- (−) Les règles changent : les fiches sont à revérifier régulièrement.
- (−) `procedures_internes.md` est fictif et visible dans le dépôt. Il démontre les rôles, il ne protège pas un vrai secret.
