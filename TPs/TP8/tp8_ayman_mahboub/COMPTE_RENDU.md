# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G2  ·  **Membres :** Ayman Mahboub  ·  **Date :** 7/12/2026

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    2 weeks ago
qwen2.5:1.5b            65ec06548149    986 MB    2 weeks ago
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code : non relevée.

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

_(à compléter par Ayman)_

**Mesuré.** Sans : 0/5  ·  Avec : 5/5. Sans schéma, le modèle entoure toujours son JSON de ` ```json `, donc la lecture échoue dès le premier caractère. Il invente aussi des symptômes hors liste (« chauffe, vibration »).

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def rediger_consigne(message: str) -> str:
    return (
        "Tu remplis une fiche d'incident à partir du message d'un technicien.\n"
        "Réponds seulement par un objet JSON avec ces champs :\n"
        "- machine : le nom de la machine citée\n"
        "- symptome : surchauffe, vibration, bruit, fuite, arret ou autre\n"
        "- urgence : 1 (faible), 2 (moyenne) ou 3 (arrêt immédiat)\n"
        "- temperature_c : la température si elle est écrite dans le message, sinon null\n\n"
        f"Message : {message}"
    )


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Fait remplir le formulaire par le LLM ; une réponse invalide lui est renvoyée une seule fois."""
    consigne = rediger_consigne(message)
    for _ in range(ESSAIS):
        reponse = llm(consigne)
        try:
            return Incident.model_validate_json(reponse)
        except ValidationError as err:
            premiere = err.errors()[0]
            champ = ".".join(str(p) for p in premiere["loc"]) or "JSON"
            consigne = (f"{rediger_consigne(message)}\n\nRéponse invalide ({champ} : {premiere['msg']}).\n"
                        f"Ta réponse était : {reponse}\nCorrige-la et rends seulement le JSON.")
    raise ValueError(f"Pas de JSON valide après {ESSAIS} essais du LLM")
```

Réponses obtenues avec le schéma pour deux messages, et le temps de réponse :

```
la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin                  (5,4 s)
{"machine": "Presse 3", "symptome": "surchauffe", "urgence": 2, "temperature_c": 85}

fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine   (5,4 s)
{"machine": "T1", "symptome": "fuite", "urgence": 3, "temperature_c": null}
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

- Message : « Compresseur C2 : bruit métallique au démarrage, rien d'urgent »
- Réponse : `{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 2, "temperature_c": null}`
- Le technicien écrit « rien d'urgent », donc l'urgence devrait être 1. Pydantic vérifie que la valeur est entre 1 et 3, pas qu'elle correspond au message.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

_(à compléter par Ayman)_

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 150, chevauchement: int = 30) -> list[str]:
    """Une fenêtre de `taille` mots qui avance de `taille - chevauchement` mots."""
    if chevauchement < 0 or chevauchement >= taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    morceaux, debut = [], 0
    while True:
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):          # la fenêtre a atteint le dernier mot
            return morceaux
        debut += taille - chevauchement


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du meilleur au moins bon."""
    vecteur = normaliser(embed([question]))[0]
    cosinus = index.vecteurs @ vecteur
    ordre = np.argsort(-cosinus)[:k]
    return [index.morceaux[i] | {"score": round(float(cosinus[i]), 3)} for i in ordre]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour deux tailles :

```
120 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 84 s
hit@1 = 0.53 (8/15 questions)
hit@3 = 0.80 (12/15 questions)

22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 59 s
hit@1 = 0.67 (10/15 questions)
hit@3 = 0.87 (13/15 questions)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 120 | 84 | 8/15 | 12/15 |
| 60, 15 | 56 | 68 | 9/15 | 13/15 |
| 150, 30 | 22 | 59 | 10/15 | 13/15 |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

« Où faut-il jeter les chiffons pleins d'huile ? » (150 mots). La réponse attendue, « fût rouge », est dans `manuel_atelier.md`. La recherche rend bien ce document en tête (0,434), mais un autre morceau, celui des huiles usagées. Le manuel traite beaucoup de sujets : le passage sur les chiffons pèse sans doute peu dans le vecteur de son morceau.

## 4. Décision : l'ADR 007 « taille des morceaux »

150 mots, chevauchement 30. Voir `docs/adr/007-taille-des-morceaux.md`.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?

   Pour pouvoir le remplacer par un faux LLM dans les tests. Sinon la CI appellerait Ollama, qui n'est pas installé sur la machine de GitHub, et les tests échoueraient.

2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?

   Non. Le faux LLM rend une bonne réponse prévue d'avance au deuxième appel. Le test prouve que notre code renvoie l'erreur une fois, pas que qwen2.5 sait en tenir compte.

3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?

   Chaque modèle place les textes dans son propre espace. Entre deux modèles, le cosinus n'a pas de sens, et les vecteurs n'ont souvent même pas la même longueur.

4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

   On ne peut pas le dire seul : un score se compare aux autres scores de la même question, avec le même modèle. Ici, un mauvais morceau obtient 0,571 pour la vidange de la presse (60 mots). 0,40 est donc plutôt faible.

## 6. Le rendu Git

_(à compléter par Ayman)_ Branche, commit et lien de la pull request.

## 7. Ce qui reste flou

_(à compléter par Ayman)_
