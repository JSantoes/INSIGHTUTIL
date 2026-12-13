"""
InsightUtil — Resolução de caminhos em tempo de execução (Dev e MSI congelado).

Garante que a aplicação funcione tanto rodando direto do repositório quanto
instalada via MSI em C:\\Program Files\\InsightUtil (onde a pasta do programa
é somente leitura e os dados mutáveis ficam em %LOCALAPPDATA%\\InsightUtil).
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_app_base_dir() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def get_user_data_dir(app_name: str = "InsightUtil") -> Path:
    override = os.getenv("INSIGHTUTIL_DATA_DIR")
    if override:
        path = Path(override).expanduser().resolve()
    elif os.name == "nt":
        local_app_data = os.getenv("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        path = Path(local_app_data) / app_name
    else:
        path = Path.home() / f".{app_name.lower()}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_env_file_path() -> Path:
    override = os.getenv("INSIGHTUTIL_ENV_FILE")
    if override:
        return Path(override).expanduser().resolve()
    if is_frozen():
        return get_user_data_dir("InsightUtil") / ".env"
    return get_app_base_dir() / ".env"


def load_app_env() -> Path | None:
    """Carrega variáveis de ambiente priorizando o .env da instância."""
    candidatos = [
        get_env_file_path(),
        get_app_base_dir() / ".env",
    ]
    carregado = None
    for env_path in candidatos:
        if env_path.exists():
            load_dotenv(env_path, override=False, encoding="utf-8")
            if carregado is None:
                carregado = env_path
    load_dotenv(override=False)
    return carregado


def get_dist_dir() -> Path:
    return get_app_base_dir() / "dist"


def get_alembic_ini_path() -> Path:
    return get_app_base_dir() / "alembic.ini"


def get_alembic_script_dir() -> Path:
    return get_app_base_dir() / "alembic"


def get_installers_search_dirs() -> list[Path]:
    base = get_app_base_dir()
    dirs = [
        base / "installers" / "output",
        base / "installers",
    ]
    if is_frozen():
        dirs.append(get_user_data_dir("InsightUtil") / "installers")
    return dirs


def find_installer_file(filename: str) -> Path | None:
    for directory in get_installers_search_dirs():
        candidate = directory / filename
        if candidate.is_file():
            return candidate
    return None
