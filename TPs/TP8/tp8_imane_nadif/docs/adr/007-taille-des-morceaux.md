# ADR 007 : taille des morceaux pour la recherche par le sens

Date : 07/12/2026 · Auteurs : Imane Nadif

## Contexte
MaintAI doit retrouver, parmi 17 documents (2367 mots), le passage qui répond à la question d'un technicien. Les documents sont découpés en morceaux dont on calcule un vecteur ; la taille des morceaux change ce que chaque vecteur représente, donc la qualité de la recherche.

## Options étudiées
1. 30 mots, chevauchement 10 : 118 morceaux, index en 76 s, hit@1 = 0,53, hit@3 = 0,80. Avantage : morceaux très ciblés. Inconvénient : ils coupent les phrases qui portent la réponse (seuil, fréquence, date), et c'est la moins bonne option sur les deux mesures.
2. 60 mots, chevauchement 15 : 55 morceaux, index en 66 s, hit@1 = 0,60, hit@3 = 0,87. Avantage : bon compromis, texte court à donner au LLM. Inconvénient : hit@1 inférieur à l'option 3.
3. 150 mots, chevauchement 30 : 22 morceaux, index en 54 s, hit@1 = 0,67, hit@3 = 0,87. Avantage : le meilleur hit@1, hit@3 égal au meilleur, index le plus rapide. Inconvénient : un morceau mélange plusieurs sujets (scores faibles, par exemple 0,434 pour la question sur les chiffons) et il est plus long à faire lire au LLM.

(Mesures faites sur les 15 questions de test.)

## Décision
Morceaux de 150 mots, chevauchement 30. Raison principale : c'est la taille qui retrouve le plus souvent le bon passage en première position (10 questions sur 15) tout en égalant le meilleur hit@3 (13 sur 15), et les petits morceaux perdent la réponse en coupant les phrases.

## Conséquences
- À la séance 11, le LLM lira les morceaux trouvés : trois morceaux de 150 mots font environ 450 mots, contre environ 180 avec 60 mots. Le prompt sera plus long, la réponse plus lente (déjà 7 à 8 s par appel sur nos PC), et un petit modèle de 1,5 milliard de paramètres peut se laisser distraire par un contexte plus gros.
- Il faudra surveiller la qualité des réponses du LLM, pas seulement hit@k : si elles se dégradent, revenir à 60 mots, qui perd seulement une question sur 15 à hit@1.
- Les écarts sont faibles : avec 15 questions, une question vaut 0,07. La décision est à revérifier avec plus de questions de test.
- Changer de taille impose de reconstruire l'index.