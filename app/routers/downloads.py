"""
InsightUtil — Router de Downloads de Instaladores MSI (com integridade SHA-256 OWASP A08)
"""

import hashlib
import os
import socket
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.runtime_paths import find_installer_file
from app.core.tenant import is_oracle
from app.crud import organizacoes as crud_orgs
from app.models.models import Usuario
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/downloads", tags=["Downloads"])

AGENT_MSI_NAME = "InsightUtil-Agente.msi"
SETUP_MSI_NAME = "InsightUtil-Setup.msi"
APP_VERSION = "1.0.0"

_SHA_CACHE: dict[tuple[str, float, int], str] = {}


def _sha256_file(path: Path) -> str:
    st = path.stat()
    key = (str(path), st.st_mtime, st.st_size)
    if key in _SHA_CACHE:
        return _SHA_CACHE[key]
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    digest = h.hexdigest()
    _SHA_CACHE[key] = digest
    return digest


def _detectar_ip_lan() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def _sugerir_url_instancia(request: Request) -> str:
    public_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if public_url:
        return public_url
    scheme = request.headers.get("x-forwarded-proto") or request.url.scheme or "http"
    host = request.headers.get("x-forwarded-host") or request.url.hostname or "localhost"
    if ":" in host:
        return f"{scheme}://{host}"
    port = request.url.port
    if host in ("0.0.0.0", "127.0.0.1", "localhost"):
        host = _detectar_ip_lan()
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        return f"{scheme}://{host}:{port}"
    return f"{scheme}://{host}"


def _clean_env(key: str) -> str:
    return os.getenv(key, "").strip().strip('"').strip("'").strip()


def _external_msi_url(tipo: str) -> str:
    env_key = "AGENT_MSI_DOWNLOAD_URL" if tipo == "agente" else "SETUP_MSI_DOWNLOAD_URL"
    return _clean_env(env_key)


def _descrever_msi(filename: str, download_path: str, tipo: str) -> dict:
    path: Path | None = find_installer_file(filename)
    if path is not None:
        size = path.stat().st_size
        return {
            "disponivel": True,
            "arquivo": filename,
            "versao": APP_VERSION,
            "tamanho_bytes": size,
            "tamanho_mb": round(size / (1024 * 1024), 2),
            "sha256": _sha256_file(path),
            "download_url": download_path,
            "external_url": None,
            "origem": "local",
        }

    ext_url = _external_msi_url(tipo)
    if ext_url:
        sha_env = _clean_env("AGENT_MSI_SHA256" if tipo == "agente" else "SETUP_MSI_SHA256") or None
        mb_raw = _clean_env("AGENT_MSI_SIZE_MB" if tipo == "agente" else "SETUP_MSI_SIZE_MB")
        try:
            tamanho_mb = round(float(mb_raw), 2) if mb_raw else 0.0
        except ValueError:
            tamanho_mb = 0.0
        return {
            "disponivel": True,
            "arquivo": filename,
            "versao": APP_VERSION,
            "tamanho_bytes": int(tamanho_mb * 1024 * 1024) if tamanho_mb else 0,
            "tamanho_mb": tamanho_mb,
            "sha256": sha_env,
            "download_url": download_path,
            "external_url": ext_url,
            "origem": "externo",
        }

    return {
        "disponivel": False,
        "arquivo": filename,
        "versao": APP_VERSION,
        "tamanho_bytes": 0,
        "tamanho_mb": 0.0,
        "sha256": None,
        "download_url": download_path,
        "external_url": None,
        "origem": "indisponivel",
    }


@router.get("/disponiveis")
async def listar_instaladores_disponiveis(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Lista os instaladores MSI disponíveis, SHA-256 e dados de conexão da tutela."""
    instancia_url = _sugerir_url_instancia(request)
    bootstrap_key = os.getenv("AGENT_BOOTSTRAP_KEY", "").strip()
    is_admin_or_oracle = str(getattr(current_user, "papel", "")).lower() in ("admin", "oraculo")

    org = (
        await crud_orgs.get_organizacao_by_id(db, current_user.id_org)
        if current_user.id_org is not None
        else None
    )

    return {
        "versao": APP_VERSION,
        "instancia_url": instancia_url,
        "api_base_url": f"{instancia_url}/api/v1",
        "organizacao_nome": org.nome if org else None,
        "enrollment_key_configurada": bool(org and org.enrollment_key_hash),
        "enrollment_key_prefix": org.enrollment_key_prefix if org else None,
        "bootstrap_configurado": bool(bootstrap_key),
        # Chave global só é exposta ao Oráculo; admins de organização usam sua própria enrollment_key rotacionável
        "bootstrap_key": bootstrap_key if is_oracle(current_user) else None,
        "pode_gerar_chave_org": is_admin_or_oracle,
        "instaladores": {
            "agente": _descrever_msi(AGENT_MSI_NAME, "/api/v1/downloads/agente-msi", "agente"),
            "setup": _descrever_msi(SETUP_MSI_NAME, "/api/v1/downloads/setup-msi", "setup"),
        },
    }


@router.get("/agente-msi")
async def baixar_agente_msi(
    current_user: Usuario = Depends(get_current_user),
):
    path = find_installer_file(AGENT_MSI_NAME)
    if path is None:
        ext_url = _external_msi_url("agente")
        if ext_url:
            return RedirectResponse(url=ext_url, status_code=302)
        raise HTTPException(
            status_code=404,
            detail=(
                f"Instalador '{AGENT_MSI_NAME}' ainda não foi gerado ou publicado. "
                "Execute .\\build-msi.ps1 ou configure AGENT_MSI_DOWNLOAD_URL no ambiente."
            ),
        )
    return FileResponse(
        path=str(path),
        media_type="application/octet-stream",
        filename=AGENT_MSI_NAME,
    )


@router.get("/setup-msi")
async def baixar_setup_msi(
    current_user: Usuario = Depends(get_current_user),
):
    path = find_installer_file(SETUP_MSI_NAME)
    if path is None:
        ext_url = _external_msi_url("setup")
        if ext_url:
            return RedirectResponse(url=ext_url, status_code=302)
        raise HTTPException(
            status_code=404,
            detail=(
                f"Instalador '{SETUP_MSI_NAME}' ainda não foi gerado ou publicado. "
                "Execute .\\build-msi.ps1 ou configure SETUP_MSI_DOWNLOAD_URL no ambiente."
            ),
        )
    return FileResponse(
        path=str(path),
        media_type="application/octet-stream",
        filename=SETUP_MSI_NAME,
    )
