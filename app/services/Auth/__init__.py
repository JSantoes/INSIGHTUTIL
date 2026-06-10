"""
Módulo de autenticação — exporta funções principais para fácil importação.

Uso:
    from app.services.Auth import get_current_user, create_access_token
    from app.services.Auth.auth_router import router as auth_router
"""

from app.services.Auth.auth_service import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    hash_password,
    oauth2_scheme,
    require_papel,
    verify_access_token,
    verify_password,
)

__all__ = [
    "create_access_token",
    "create_refresh_token",
    "get_current_user",
    "hash_password",
    "oauth2_scheme",
    "require_papel",
    "verify_access_token",
    "verify_password",
]
