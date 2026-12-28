"""LLM local (Ollama) et extraction d'un incident depuis un message de technicien."""
import os
from collections.abc import Callable
from typing import Literal

import httpx
from pydantic import BaseModel, ValidationError

LLM = Callable[[str, dict | None], str]


class Incident(BaseModel):
    machine: str
    symptome: str
    urgence: Literal["faible", "moyenne", "haute"]


def ollama(prompt: str, schema: dict | None = None) -> str:
    body = {"model": os.getenv("MAINTAI_LLM_MODEL", "qwen2.5:3b"), "prompt": prompt,
            "stream": False, "options": {"temperature": 0}}
    if schema:
        body["format"] = schema
    url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    r = httpx.post(f"{url}/api/generate", json=body, timeout=120)
    r.raise_for_status()
    return r.json()["response"]


def extract_incident(message: str, llm: LLM = ollama) -> Incident:
    """Réessaie une seule fois, en renvoyant l'erreur de validation au modèle."""
    prompt = ("Extrais l'incident en JSON (machine, symptome, urgence faible/moyenne/haute).\n"
              f"Message : {message}")
    schema = Incident.model_json_schema()
    try:
        return Incident.model_validate_json(llm(prompt, schema))
    except ValidationError as error:
        return Incident.model_validate_json(llm(f"{prompt}\nCorrige cette erreur : {error}", schema))
