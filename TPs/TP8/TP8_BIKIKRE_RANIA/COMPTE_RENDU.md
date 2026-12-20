# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :*4*   ·  **Membre :*Rania*  ·  **Date :*07/12/2026* …



---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
(.venv) PS D:\S9\DevAppInT\Projet_Prediction_Elec> ollama list
NAME                    ID              SIZE      MODIFIED      
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    9 seconds ago    
qwen2.5:1.5b            65ec06548149    986 MB    4 minutes ago    
llama3.2:1b             baf6a787fdff    1.3 GB    3 months ago     
llama3.2:latest         a80c4f17acd5    2.0 GB    3 months ago  
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
===================== 17 failed, 56 passed, 4 warnings in 42.19s ======================```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 0 ds 3.41s ·  Avec : 5 ds 3.39s

Votre classe `Incident` et votre fonction `extraire_incident` :

```
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)



def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""

    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )

    for tentative in range(2):
        brut = llm(consigne)

        try:
            return Incident.model_validate_json(brut)

        except ValidationError as err:
            if tentative == 0:
                erreur = err.errors()[0]["msg"]
                consigne += (
                    f"\n\nRéponse invalide : {erreur}. "
                    "Corrige ta réponse et retourne uniquement un JSON valide."
                )

    raise ValueError("Le LLM n'a pas produit de JSON valide")

```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

…

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")

    mots = texte.split()
    if not mots:
        return []

    pas = taille - chevauchement
    morceaux = []

    for debut in range(0, len(mots), pas):
        morceau = mots[debut:debut + taille]
        morceaux.append(" ".join(morceau))

        if debut + taille >= len(mots):
            break

    return morceaux
    

def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""

    vecteur_question = normaliser(embed([question]))
    scores = index.vecteurs @ vecteur_question[0]

    indices = np.argsort(scores)[::-1][:k]

    resultats = []

    for i in indices:
        resultats.append({
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        })

    return resultats
    
    ```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
python -m maintai.rag.index
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 90 s -> D:\S9\DevAppInT\Projet_Prediction_Elec\TPs\TP8\TP8_BIKIKRE_RANIA\index

python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
0.670  procedure_vibration.md           # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.637  procedure_vibration.md           et 15 mm/s, la machine reste en service mais une inspection est progra...
0.579  procedure_vibration.md           dans le registre de maintenance. La remise en service n'est autorisée ...


```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---:|---:|---:|---:|
| 60, 15 | 55 | 90 | 0,60 (9/15) | 0,87 (13/15) |
| 30, 10 | 118 | 14 | 0,53 (8/15) | 0,73 (11/15) |
| 150, 30 | 22 | 7 | 0,67 (10/15) | 0,87 (13/15) |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

La recherche a retourné en premier un morceau décrivant la procédure générale de gestion des vibrations (score : 0,670), au lieu du morceau contenant directement le seuil de 15 mm/s (score : 0,637). Cela s’explique par la proximité sémantique entre les deux passages : le système a privilégié le sujet général plutôt que l’information précise recherchée.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

## 5. Questions de compréhension

**1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?**

Cela permet de séparer la logique d'extraction du modèle utilisé et de faciliter les tests avec un faux LLM. Sans cela, la CI devrait accéder au vrai modèle Ollama, ce qui nécessiterait son installation et son démarrage et rendrait les tests plus lents et dépendants de l'environnement.

**2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?**

Non. Le test vérifie le comportement de la fonction avec un faux LLM qui simule une réponse invalide puis une correction. Il ne garantit pas que le vrai modèle corrigera toujours ses erreurs.

**3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?**

Parce que le même modèle garantit que les documents et les questions sont transformés dans le même espace vectoriel. Cela permet de comparer correctement leurs vecteurs et de calculer leur similarité.

**4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?**

Pas nécessairement. Un score de 0,40 indique une certaine similarité, mais il faut le comparer aux scores des autres morceaux et vérifier si le passage répond réellement à la question.

## 6. Le rendu Git

Branche : tp8-bikikre-rania

Commits : 6a6db869 (HEAD -> feature/tp8-bikikre-rania, origin/feature/tp8-bikikre-rania) feat(tp8): implement structured extraction and RAG indexing

Lien de la pull request : https://github.com/rania-532/Prevision_consommation_electrique_batiments/pull/58

État de la CI : verte 

## 7. Ce qui reste flou

La manière de déterminer un seuil de similarité fiable pour distinguer les morceaux réellement pertinents des morceaux simplement proches sémantiquement.

