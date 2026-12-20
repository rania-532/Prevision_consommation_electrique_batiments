"""Authentification par clé API (en-tête X-API-Key) et rôles : technicien ou admin."""
import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from maintai.config import get_settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Refuse la requête si la clé est absente ou fausse ; sinon rend le rôle de la clé."""
    s = get_settings()

    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API absente ou invalide",
        )

    # La clé administrateur est vérifiée en premier
    if s.admin_key and secrets.compare_digest(x_api_key, s.admin_key):
        return "admin"

    if s.api_key and secrets.compare_digest(x_api_key, s.api_key):
        return "technicien"

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Clé API absente ou invalide",
    )


def require_admin(role: Annotated[str, Depends(require_api_key)]) -> str:
    """Une clé valide ne suffit pas : il faut la clé admin (403 sinon)."""
    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé à l'administrateur",
        )
    return role