"""Authentification par clé dans l'en-tête X-API-Key."""
import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from maintai.config import get_settings

header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(header)) -> str:
    """Renvoie le rôle associé à la clé."""
    admin = get_settings().admin_key
    if admin and key and secrets.compare_digest(key.encode(), admin.encode()):
        return "admin"
    expected = get_settings().api_key
    if expected is None:
        raise HTTPException(500, "Clé API non configurée sur le serveur")
    if key is None or not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(401, "Clé API absente ou invalide")
    return "technicien"
