# ADR 010 : rôles et sécurité

**Statut** : accepté

**Date** : 24/12/2026 · **Auteur(e)** : Ayman Mahboub

**Preuves** : `monprojet/api/security.py`, `monprojet/rag/answer.py`, `tests/test_api.py`, `tests/test_securite_rag.py`

## Contexte

Certains documents sont réservés au gestionnaire. Un modèle de langage peut être manipulé par une question : la protection ne doit donc pas dépendre de lui.

## Options considérées

| # | Option | Pour | Contre |
|---|---|---|---|
| A | Demander au modèle de ne pas révéler les documents internes | rien à coder | contournable par injection |
| B | **Filtrer les morceaux par rôle avant la recherche** | le modèle ne reçoit jamais le texte interdit | il faut un niveau d'accès par document |
| C | Comptes utilisateurs avec mot de passe | identité de chacun | trop lourd pour ce projet |

## Décision

Option B, avec une clé d'API par rôle dans l'en-tête `X-API-Key`. Les clés sont dans `.env`, jamais dans Git.

| Rôle | Prévisions | Documents publics | Documents internes | Réindexer |
|---|---|---|---|---|
| lecteur | oui | oui | non | non |
| gestionnaire | oui | oui | oui | non |
| admin | oui | oui | oui | oui |

| Menace | Mesure |
|---|---|
| Injection dans la question | filtre par rôle avant la recherche, consignes qui traitent la question comme une donnée |
| Document piégé dans le corpus | corpus relu et versionné dans Git, monté en lecture seule dans Docker |
| Fuite d'un document interne | texte témoin (canari) recherché dans les réponses, tests avec un modèle qui recopie tout |
| Clé devinée ou absente | erreur 401, comparaison à durée constante ; sans `API_KEYS`, tout est refusé |
| Question démesurée | 500 caractères au maximum, erreur 422 |
| Réponse inventée | seuil de score, refus, sources affichées (ADR 009) |
| Envoi de données à un tiers | modèles exécutés en local avec Ollama |

## Conséquences

- (+) Même un modèle qui obéit à l'attaque ne peut pas révéler un texte qu'il n'a pas reçu.
- (+) Les tests de sécurité tournent sans Ollama.
- (−) `/batiments` et `/prevision` demandent maintenant une clé : un ancien client sans clé reçoit 401.
- (−) Une clé est partagée par toutes les personnes d'un même rôle : on ne sait pas qui a posé une question.
- (−) Pas de limite de débit, de rotation des clés ni de HTTPS : à ajouter avant toute mise en ligne.
- (−) Le canari détecte une copie exacte, pas une reformulation.
