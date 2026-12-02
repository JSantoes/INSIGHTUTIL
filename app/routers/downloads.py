"""
InsightUtil — Router de Downloads de Instaladores MSI

Permite que usuários autenticados baixem diretamente pelo painel web:
- InsightUtil-Agente.msi (instalador do agente para dispositivos monitorados)
- InsightUtil-Setup.msi (instalador completo de nova instância do InsightUtil)
"""

import os
import socket
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from app.core.dependencies import get_current_user
from app.core.runtime_paths import find_installer_file
from app.models.models import Usuario

router = APIRouter(prefix="/api/v1/downloads", tags=["Downloads"])

AGENT_MSI_NAME = "InsightUtil-Agente.msi"
SETUP_MSI_NAME = "InsightUtil-Setup.msi"
APP_VERSION = "1.0.0"


def _detectar_ip_lan() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def _sugerir_url_instancia(request: Request) -> str:
    scheme = request.url.scheme or "http"
    host = request.url.hostname or "localhost"
    port = request.url.port
    if host in ("0.0.0.0", "127.0.0.1", "localhost"):
        host = _detectar_ip_lan()
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        return f"{scheme}://{host}:{port}"
    return f"{scheme}://{host}"


def _descrever_msi(filename: str, download_path: str) -> dict:
    path: Path | None = find_installer_file(filename)
    if path is None:
        return {
            "disponivel": False,
            "arquivo": filename,
            "versao": APP_VERSION,
            "tamanho_bytes": 0,
            "tamanho_mb": 0.0,
            "download_url": download_path,
        }
    size = path.stat().st_size
    return {
        "disponivel": True,
        "arquivo": filename,
        "versao": APP_VERSION,
        "tamanho_bytes": size,
        "tamanho_mb": round(size / (1024 * 1024), 2),
        "download_url": download_path,
    }


@router.get("/disponiveis")
async def listar_instaladores_disponiveis(
    request: Request,
    current_user: Usuario = Depends(get_current_user),
):
    """Lista os instaladores MSI disponíveis e os dados de conexão desta instância."""
    instancia_url = _sugerir_url_instancia(request)
    bootstrap_key = os.getenv("AGENT_BOOTSTRAP_KEY", "").strip()
    is_admin = str(getattr(current_user, "papel", "")).lower() == "admin"

    return {
        "versao": APP_VERSION,
        "instancia_url": instancia_url,
        "api_base_url": f"{instancia_url}/api/v1",
        "bootstrap_configurado": bool(bootstrap_key),
        "bootstrap_key": bootstrap_key if is_admin else None,
        "instaladores": {
            "agente": _descrever_msi(AGENT_MSI_NAME, "/api/v1/downloads/agente-msi"),
            "setup": _descrever_msi(SETUP_MSI_NAME, "/api/v1/downloads/setup-msi"),
        },
    }


@router.get("/agente-msi")
async def baixar_agente_msi(
    current_user: Usuario = Depends(get_current_user),
):
    path = find_installer_file(AGENT_MSI_NAME)
    if path is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Instalador '{AGENT_MSI_NAME}' ainda não foi gerado. "
                "Execute .\\build-msi.ps1 para gerar os pacotes MSI."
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
        raise HTTPException(
            status_code=404,
            detail=(
                f"Instalador '{SETUP_MSI_NAME}' ainda não foi gerado. "
                "Execute .\\build-msi.ps1 para gerar os pacotes MSI."
            ),
        )
    return FileResponse(
        path=str(path),
        media_type="application/octet-stream",
        filename=SETUP_MSI_NAME,
    )
