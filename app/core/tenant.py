"""
InsightUtil — Isolamento Multi-Tenant e Controle do Modo Oráculo

Feature flag:
  ENABLE_ORACLE_MODE=true  -> habilita visão global do perfil `oraculo` (pré-lançamento)
  ENABLE_ORACLE_MODE=false -> desativa completamente o módulo Oráculo para lançamento oficial
"""

import os

from fastapi import HTTPException, status

from app.models.models import Usuario


def _clean_env(name: str, default: str = "") -> str:
    raw = os.getenv(name, default)
    if raw is None:
        return default
    return raw.strip().strip('"').strip("'").strip()


def is_oracle_mode_enabled() -> bool:
    return _clean_env("ENABLE_ORACLE_MODE", "true").lower() in ("true", "1", "yes", "sim")


def get_oracle_email() -> str:
    return _clean_env("ORACLE_EMAIL", "").lower()


def is_oracle(user: Usuario | None) -> bool:
    if user is None:
        return False
    return str(getattr(user, "papel", "")).lower() == "oraculo" and is_oracle_mode_enabled()


def resolve_org_scope(user: Usuario, requested_org_id: int | None = None) -> int | None:
    """
    Determina o escopo `id_org` efetivo para consultas:
    - Oráculo (quando habilitado): pode ver todas as instâncias (`None`) ou filtrar por `requested_org_id`.
    - Demais perfis (admin/analista/operador): SEMPRE restritos ao próprio `user.id_org`.
    """
    if is_oracle(user):
        return requested_org_id
    if requested_org_id is not None and user.id_org is not None and requested_org_id != user.id_org:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado a dados de outra organização/instância.",
        )
    return user.id_org


def assert_same_org(user: Usuario, resource_org_id: int | None, recurso: str = "Recurso") -> None:
    """Bloqueia IDOR entre organizações (OWASP A01)."""
    if is_oracle(user):
        return
    if resource_org_id is not None and user.id_org is not None and resource_org_id != user.id_org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{recurso} não encontrado",
        )
