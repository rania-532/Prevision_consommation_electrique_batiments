# ADR 008 : réponses et citations de l'assistant de maintenance

Date : 14/12/2026 · Auteurs : Ayman Mahboub

## Contexte
L'assistant de MaintAI répond aux questions des techniciens à partir des 18 documents de `corpus/`
(23 morceaux de 150 mots, chevauchement 30, voir ADR 007). Un petit modèle local (`qwen2.5:1.5b`, sur CPU)
invente volontiers : une réponse fausse donnée avec assurance à un technicien peut causer une panne ou un accident.
Il faut donc décider combien de morceaux donner au LLM (k), à partir de quel score un morceau est jugé pertinent
(`SCORE_MIN`), comment citer les sources, et quoi répondre quand rien de pertinent n'est trouvé.

## Options étudiées
Mesures sur les 15 questions de `rag_eval/questions.jsonl` et les 5 de `rag_eval/hors_corpus.jsonl`,
embedding `qwen3-embedding:0.6b`. Un « hit » : un morceau gardé (score ≥ 0,35) du bon document contenant la réponse attendue.

| k | hit@k (score ≥ 0,35) | Mots ajoutés à la consigne |
|---|---|---|
| 1 | 10/15 | ~150 |
| 3 | 13/15 | ~450 |
| 5 | 14/15 | ~750 |

Scores du meilleur morceau pour les questions hors corpus :

| Question hors corpus | Meilleur score | Passe 0,35 ? |
|---|---|---|
| Capitale du Maroc | 0,198 | non : refusée sans appeler le LLM (5 s) |
| Directeur de l'usine | 0,341 | non : refusée sans appeler le LLM (5 s) |
| Prix du roulement 6205 (technicien) | 0,394 | oui : le LLM répond « Je ne trouve pas » |
| Durée de vie d'une batterie de chariot | 0,488 | oui : réponse hors sujet mais citée |
| Couple de serrage, presse 3 | 0,616 | oui : le LLM répond « Je ne trouve pas » |

1. **k = 1** : consigne courte et rapide, mais 5 questions sur 15 n'ont pas le bon morceau.
2. **k = 3** : 13/15, environ 450 mots ajoutés, 18,7 s en moyenne par réponse.
3. **k = 5** : un seul hit de plus (14/15) pour 300 mots de plus. Un modèle de 1,5 milliard de paramètres
   se perd davantage dans une consigne longue, et le temps de réponse augmente.
4. **Seuil 0,30** : laisserait passer « directeur de l'usine » (0,341) jusqu'au LLM.
   **Seuil 0,45** : ferait perdre 2 bonnes questions dont le meilleur morceau est sous 0,45
   (graisses 0,415 ; chiffons 0,434).
   Le meilleur cosinus va de 0,415 à 0,733 pour les questions du corpus, et de 0,198 à 0,616 pour les questions hors corpus :
   les deux familles se chevauchent, aucun seuil ne les sépare.

Réponses jugées à la main avec k = 3 et le seuil 0,35 :
- 15 questions du corpus : 10 justes, 3 fausses mais citées, 2 « Je ne trouve pas » ;
- 5 questions hors corpus : 4 « Je ne trouve pas », 1 réponse à côté (batterie de chariot).

## Décision
- **k = 3 et `SCORE_MIN` = 0,35**. C'est le meilleur compromis entre rappel (13/15) et taille de la consigne,
  et le seuil écarte les questions sans aucun rapport sans dépenser un appel au LLM.
- **Citations** : le LLM rend un JSON `{"reponse", "sources"}` imposé par le schéma, et `sources` est **obligatoire**.
  Le code ne garde que les sources réellement données au LLM, sans doublon. L'interface affiche le nom du fichier.
- **Rien de pertinent** : l'assistant répond exactement « Je ne trouve pas la réponse dans les documents. »,
  avec une liste de sources vide, dans quatre cas : aucun morceau au-dessus du seuil, JSON invalide,
  aucune source vérifiable, ou le LLM dit lui-même ne pas trouver.

## Conséquences
- Une réponse sans source vérifiable n'est jamais montrée au technicien.
- Le seuil ne suffit pas : des questions hors corpus atteignent 0,616. Le refus repose alors sur le LLM,
  qui s'est trompé une fois sur cinq (batterie de chariot).
- La vérification des sources prouve que le document a été **fourni**, pas que la réponse lui est **fidèle**.
  Mesuré : 3 réponses fausses sur 15 citaient un vrai document (presse brûlante, bruit du compresseur, chiffons).
- À surveiller : refaire la mesure si le corpus grandit (le seuil 0,35 dépend du modèle d'embedding),
  et envisager un modèle plus grand si le taux de réponses fausses citées reste à 20 %.
