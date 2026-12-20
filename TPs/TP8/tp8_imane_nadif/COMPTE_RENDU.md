# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G2  ·  **Membres :** Imane Nadif  ·  **Date :** 07/12/2026  **Heure :** 12:00

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
(collez ici)
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
 16 failed, 57 passed, 4 warnings in 69.16s (0:01:09)
```

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 1/5  ·  Avec : 5/5

Justification : sans schéma imposé, un petit modèle (qwen2.5:1.5b) ajoute souvent du texte autour du JSON, des ```json, ou invente des noms de champs (« symptom », « urgency »), donc Pydantic rejette la plupart des réponses. Avec le schéma imposé dans le champ `format` d'Ollama, le modèle ne peut écrire que ce qui respecte la forme du formulaire, donc la forme est toujours valide. Mais valide ne veut pas dire juste : le contenu peut rester faux.

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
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
    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            consigne += f"\n\nRéponse invalide : {err.errors()[0]['msg']}"
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
Temps : 7,96 s

python -m maintai.llm "pompe P7 un peu chaude (62 degrés) mais tourne normalement"
{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}
Temps : 7,17 s
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : « pompe P7 un peu chaude (62 degrés) mais tourne normalement ».
Réponse : `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}`.
Ce qui est faux : le JSON passe la vérification de Pydantic (valeur permise pour `symptome`, urgence entre 1 et 3, température dans les bornes), mais le message décrit un léger échauffement sur une machine qui tourne normalement. On attendait `surchauffe` plutôt que `autre`, et une urgence de 1 plutôt que 2. Pydantic vérifie la forme, pas la vérité du contenu.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

hit@1 : 30 mots  ·  hit@3 : 150 mots

Justification : un petit morceau (30 mots) porte une seule idée, donc son vecteur est précis et le bon passage a plus de chances d'arriver en première position. Un grand morceau (150 mots) mélange plusieurs idées, donc il est moins précis en première position, mais comme il y a beaucoup moins de morceaux, les trois meilleurs couvrent une grande partie du corpus et le bon passage a plus de chances d'y figurer.

**Constat après mesure :** la prédiction sur hit@3 est à moitié juste (150 mots est bien au niveau du meilleur : 0,87), mais celle sur hit@1 est fausse : 150 mots a le meilleur hit@1 (0,67) et 30 mots le plus faible (0,53). Les petits morceaux coupent les phrases qui portent la réponse (un seuil, une consigne), si bien que le bon passage est éclaté et que son morceau ne remonte pas en premier. Je m'étais trompée sur l'effet de la précision.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement
    morceaux = []
    for debut in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    meilleurs = np.argsort(scores)[::-1][:k]
    return [
        {
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        }
        for i in meilleurs
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
python -m maintai.rag.index --taille 30 --chevauchement 10
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 76 s -> C:\Users\andal\Downloads\tp8_Imane_Nadif\index

python -m maintai.rag.evaluate
hit@3 = 0.80 (12/15 questions)
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?

python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?

python -m maintai.rag.index --taille 150 --chevauchement 30
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 54 s -> C:\Users\andal\Downloads\tp8_Imane_Nadif\index

python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?

python -m maintai.rag.evaluate -k 1
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?

(mesure de référence, taille par défaut 60, chevauchement 15)
python -m maintai.rag.index
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 66 s -> C:\Users\andal\Downloads\tp8_Imane_Nadif\index

python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
0.666  procedure_vibration.md           # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.635  procedure_vibration.md           et 15 mm/s, la machine reste en service mais une inspection est progra...
0.577  procedure_vibration.md           dans le registre de maintenance. La remise en service n'est autorisée ...

python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)

python -m maintai.rag.evaluate -k 1
hit@1 = 0.60 (9/15 questions)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 76 | 0,53 (8/15) | 0,80 (12/15) |
| 150, 30 | 22 | 54 | 0,67 (10/15) | 0,87 (13/15) |
| 60, 15 (référence) | 55 | 66 | 0,60 (9/15) | 0,87 (13/15) |

Avec 15 questions, une question de différence vaut 0,07 : les écarts sont faibles et à lire avec prudence.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Question : « Que faire si la vibration dépasse 15 mm/s ? » (taille 60, chevauchement 15, hit@1).
Le morceau rendu en premier (score 0,666) est l'introduction de `procedure_vibration.md` (« Cette procédure s'applique à toutes l… »). Celui qui contient le seuil de 15 mm/s arrive en deuxième (0,635). La source est la bonne, mais le premier morceau parle de la vibration en général : il est très proche de la question par le sens, sans contenir la réponse précise. Selon moi, la recherche par le sens rapproche des thèmes plus que des chiffres exacts, donc un passage d'introduction peut passer devant le passage qui donne le seuil.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?

   Parce qu'ainsi on peut lui passer un faux LLM (une simple fonction qui renvoie des réponses prévues) dans les tests, et le vrai LLM (`ollama_incident`) en service. Le code de `extraire_incident` reste le même dans les deux cas. Sans ce paramètre, la fonction appellerait toujours Ollama : dans la CI de GitHub, Ollama et ses modèles ne sont pas installés, donc les tests échoueraient avec une `ConnectError`. Même avec Ollama, un test durerait environ 7 à 8 secondes et donnerait des réponses qui varient, donc non reproductibles. Ce paramètre permet aussi de passer à une API payante en changeant une seule fonction.

2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?

   Non. Ce test utilise un faux LLM scripté : première réponse invalide, seconde valide. Il prouve que notre code fait bien ce qu'il doit : détecter l'erreur, la renvoyer une fois au modèle dans la consigne, puis accepter la seconde réponse. Il ne dit rien sur la capacité du vrai modèle (qwen2.5:1.5b) à tenir compte de l'erreur. Pour le savoir, il faudrait mesurer sur le vrai modèle. De plus, avec le schéma imposé, la forme est presque toujours valide dès le premier essai (5/5 chez nous), donc la seconde chance sert rarement.

3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?

   Chaque modèle d'embedding range les textes dans son propre espace de nombres : ses directions et même parfois le nombre de dimensions n'ont aucun rapport avec celles d'un autre modèle. Le cosinus n'a de sens que si la question et les morceaux sont dans le même espace. Avec deux modèles différents, les scores seraient sans signification et la recherche rendrait des morceaux au hasard. Si on change de modèle d'embedding, il faut donc reconstruire tout l'index.

4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

   Non, pas vraiment. Dans le polycopié, deux textes de sens voisin ont un cosinus d'environ 0,63 et une phrase sans rapport environ 0,38, donc 0,40 est proche du niveau « sans rapport ». Nos recherches réussies donnent plutôt 0,6 à 0,67 (par exemple 0,666 pour la vibration). Un score se lit surtout par comparaison avec les autres morceaux de la même recherche : pour la question sur les chiffons, le meilleur score n'était que 0,434, signe d'une correspondance faible.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

…

## 7. Ce qui reste flou

…
