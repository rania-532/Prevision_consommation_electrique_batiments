"""Clés d'API et rôles. Les clés viennent de la variable d'environnement API_KEYS."""

import hmac
import os
from collections.abc import Callable

from fastapi import Depends, Header, HTTPException

ORDRE = {"lecteur": 1, "gestionnaire": 2, "admin": 3}


def charger_cles() -> dict[str, str]:
    """Lit « cle:role,cle:role ». Une entrée incomplète ou de rôle inconnu est ignorée."""
    cles: dict[str, str] = {}
    for entree in os.getenv("API_KEYS", "").split(","):
        cle, _, role = entree.strip().rpartition(":")
        if cle and role in ORDRE:
            cles[cle] = role
    return cles


def role_courant(x_api_key: str | None = Header(default=None)) -> str:
    recue = (x_api_key or "").encode()
    role = None
    for cle, role_cle in charger_cles().items():
        if hmac.compare_digest(cle.encode(), recue):  # durée indépendante du contenu
            role = role_cle
    if role is None:
        raise HTTPException(status_code=401, detail="Clé d'API absente ou invalide")
    return role


def exiger(role_minimum: str) -> Callable[[str], str]:
    def verifier(role: str = Depends(role_courant)) -> str:
        if ORDRE[role] < ORDRE[role_minimum]:
            raise HTTPException(status_code=403, detail="Rôle insuffisant")
        return role
    return verifier
