# ADR 009 : Choix du seuil d'alerte selon le coût des erreurs

Date : 21/12/2026 · Auteur : BIKIKRE Rania

## Contexte

Le modèle MaintAI estime la probabilité de panne d'une machine à partir de quatre variables de capteurs. Le seuil de décision détermine si une alerte est déclenchée.

Les deux types d'erreurs n'ont pas le même coût pour l'atelier :
- Une panne non détectée (faux négatif) coûte 10 000 DH.
- Une fausse alerte (faux positif) coûte 1 500 DH.

Il est donc nécessaire de choisir un seuil qui limite le coût global des erreurs, tout en conservant un rappel et une précision acceptables.

## Options étudiées

Plusieurs seuils ont été évalués sur le jeu de test de 1 000 relevés.

Le seuil théorique minimisant le coût attendu est :

1500 / (10000 + 1500) = 0,130.

Les essais expérimentaux montrent que le seuil mesuré le moins coûteux est 0,15.

À titre de comparaison :
- Au seuil de 0,15 : 119 vrais positifs, 119 faux positifs, 17 faux négatifs et 745 vrais négatifs. Le coût total est de 348 500 DH.
- Au seuil de 0,30 : 102 vrais positifs, 62 faux positifs, 34 faux négatifs et 802 vrais négatifs. Le coût total est de 433 000 DH.
- Au seuil de 0,50 : 78 vrais positifs, 28 faux positifs, 58 faux négatifs et 836 vrais négatifs. Le coût total est de 622 000 DH.

## Décision

Le seuil retenu est **0,15**.

Il correspond au coût total mesuré le plus faible sur le jeu de test : 348 500 DH pour 1 000 relevés.

À ce seuil, le rappel est de 0,875 et la précision de 0,500. Le modèle détecte donc 119 pannes sur les 136 pannes présentes dans le jeu de test.

## Conséquences

Avec ce seuil, l'atelier reçoit 238 alertes pour 1 000 relevés :
- 119 alertes correspondent à de véritables pannes.
- 119 alertes sont des fausses alertes.
- 17 pannes restent non détectées.

Le seuil de 0,15 privilégie la détection des pannes, car le coût d'une panne non détectée est nettement supérieur à celui d'une fausse alerte.

Ce choix dépend des coûts retenus. Si les coûts ou les conditions de fonctionnement de l'atelier évoluent, le seuil devra être réévalué.