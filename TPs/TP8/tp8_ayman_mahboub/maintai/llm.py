"""Du message libre d'un technicien à un incident vérifié, avec un LLM local (Ollama).

Usage : python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
"""
import json
import sys
from collections.abc import Callable
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from maintai.config import get_settings

LLM = Callable[[str], str]      # un texte en entrée, un texte en sortie
ESSAIS = 2                      # la première réponse, puis une seule correction


class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def ollama(consigne: str, schema: dict | None = None) -> str:
    """Envoie la consigne à Ollama ; si un schéma est donné, la réponse est forcée de le respecter."""
    s = get_settings()
    corps = {
        "model": s.llm_model,
        "messages": [{"role": "user", "content": consigne}],
        "options": {"temperature": 0},
        "stream": False,
    }
    if schema is not None:
        corps["format"] = schema
    r = httpx.post(f"{s.llm_url}/api/chat", json=corps, timeout=120)
    r.raise_for_status()
    return r.json()["message"]["content"]


def ollama_incident(consigne: str) -> str:
    """Le LLM utilisé en service : Ollama avec le schéma d'Incident."""
    return ollama(consigne, schema=Incident.model_json_schema())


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


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print('Usage : python -m maintai.llm "message du technicien"')
        return 2
    print(json.dumps(extraire_incident(" ".join(argv), ollama_incident).model_dump(), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
