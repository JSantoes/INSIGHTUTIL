"""
Script cx_Freeze para gerar o instalador Windows MSI completo da instância:
    installers/output/InsightUtil-Setup.msi

Inclui:
- Executável InsightUtil.exe (Assistente de primeiro uso + Launcher + FastAPI/Uvicorn)
- Frontend Vue 3 compilado (dist/)
- Migrations Alembic (alembic.ini + alembic/)
- Agente local integrado (app/services/agenteV0.2.py)
- Instalador do Agente (InsightUtil-Agente.msi) embutido para download direto pelo painel
"""

import sys
import time
from pathlib import Path
from cx_Freeze import Executable, setup
from cx_Freeze.hooks import _anyio_ as _cx_anyio_hook

# Resiliencia contra ValueError: FCI error 1 (bloqueio transitorio de antivirus/I/O no FCICreate)
try:
    import msilib as _msilib

    _orig_cab_commit = _msilib.CAB.commit

    def _resilient_cab_commit(self, db):
        last_err = None
        for attempt in range(1, 5):
            try:
                return _orig_cab_commit(self, db)
            except ValueError as exc:
                if "FCI error" not in str(exc) or attempt == 4:
                    raise
                last_err = exc
                time.sleep(1.5 * attempt)
        if last_err:
            raise last_err

    _msilib.CAB.commit = _resilient_cab_commit
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _safe_anyio_hook(self, finder, module):
    """Compatibiliza o hook do cx_Freeze com anyio 4.12+ (onde alguns submodulos sao opcionais)."""
    finder.exclude_module("anyio.pytest_plugin")
    for sub in (
        "anyio._backends._asyncio",
        "anyio.from_thread",
        "anyio.functools",
        "anyio.itertools",
        "anyio.to_interpreter",
        "anyio.to_process",
        "anyio.to_thread",
    ):
        try:
            finder.include_module(sub)
        except ImportError:
            pass


_cx_anyio_hook.Hook.anyio = _safe_anyio_hook

ICON_PATH = ROOT / "packaging" / "assets" / "insightutil.ico"
OUTPUT_DIR = ROOT / "installers" / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

include_files = [
    (str(ROOT / "dist"), "dist"),
    (str(ROOT / "alembic.ini"), "alembic.ini"),
    (str(ROOT / "alembic" / "env.py"), "alembic/env.py"),
    (str(ROOT / "alembic" / "script.py.mako"), "alembic/script.py.mako"),
    (str(ROOT / "app" / "services" / "agenteV0.2.py"), "app/services/agenteV0.2.py"),
    (str(ICON_PATH), "assets/insightutil.ico"),
]

# Inclui apenas scripts .py de migrations (sem __pycache__ para reduzir arquivos/caminhos longos)
for mig in sorted((ROOT / "alembic" / "versions").glob("*.py")):
    include_files.append((str(mig), f"alembic/versions/{mig.name}"))

agent_msi = OUTPUT_DIR / "InsightUtil-Agente.msi"
if agent_msi.is_file():
    include_files.append((str(agent_msi), "installers/InsightUtil-Agente.msi"))

default_cfg = ROOT / "packaging" / "default_config.json"
if default_cfg.is_file():
    include_files.append((str(default_cfg), "default_config.json"))

build_exe_options = {
    "build_exe": str(ROOT / "installers" / "build" / "server"),
    "path": [str(ROOT), *sys.path],
    "packages": [
        "app",
        "fastapi",
        "starlette",
        "uvicorn",
        "pydantic",
        "pydantic_core",
        "email_validator",
        "sqlalchemy",
        "sqlalchemy.dialects.postgresql",
        "asyncpg",
        "psycopg2",
        "alembic",
        "mako",
        "jose",
        "cryptography",
        "bcrypt",
        "passlib",
        "dotenv",
        "anyio",
        "h11",
        "websockets",
        "websocket",
        "psutil",
        "requests",
        "tkinter",
        "urllib3",
        "certifi",
        "charset_normalizer",
        "idna",
        "email",
        "logging",
        "asyncio",
        "ipaddress",
        "ssl",
        "json",
    ],
    "includes": [
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.protocols.websockets.websockets_impl",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "sqlalchemy.ext.asyncio",
        "sqlalchemy.dialects.postgresql.asyncpg",
        "sqlalchemy.dialects.postgresql.psycopg2",
        "asyncpg.pgproto.pgproto",
        "passlib.handlers.bcrypt",
    ],
    "excludes": [
        "PIL",
        "cx_Freeze",
        "setuptools",
        "pytest",
        "unittest",
        "test",
        "tkinter.test",
        "sqlalchemy.testing",
        "websocket.tests",
        "lib2to3",
        "distutils",
        "pip",
        "wheel",
        "cpuinfo",
    ],
    "include_files": include_files,
    "optimize": 1,
}

shortcut_table = [
    (
        "DesktopShortcut",
        "DesktopFolder",
        "InsightUtil",
        "TARGETDIR",
        "[TARGETDIR]InsightUtil.exe",
        None,
        "Iniciar instância do InsightUtil (Painel + API)",
        None,
        None,
        None,
        None,
        "TARGETDIR",
    ),
    (
        "StartMenuShortcut",
        "ProgramMenuFolder",
        "InsightUtil",
        "TARGETDIR",
        "[TARGETDIR]InsightUtil.exe",
        None,
        "Iniciar instância do InsightUtil (Painel + API)",
        None,
        None,
        None,
        None,
        "TARGETDIR",
    ),
]

bdist_msi_options = {
    "upgrade_code": "{7B2D91E4-3C8A-4D62-B845-1F7E9A2C0001}",
    "add_to_path": False,
    "all_users": False,
    "install_icon": str(ICON_PATH),
    "initial_target_dir": r"[LocalAppDataFolder]\Programs\InsightUtil",
    "product_name": "InsightUtil",
    "output_name": "InsightUtil-Setup.msi",
    "dist_dir": str(OUTPUT_DIR),
    "launch_on_finish": True,
    "data": {"Shortcut": shortcut_table},
    "summary_data": {
        "author": "InsightUtil",
        "comments": "Plataforma InsightUtil de monitoramento de hosts e telemetria em tempo real",
        "keywords": "InsightUtil;Monitoramento;Telemetria;NOC;FastAPI;Vue",
    },
}

executables = [
    Executable(
        script=str(ROOT / "packaging" / "server_launcher.py"),
        base="gui",
        target_name="InsightUtil.exe",
        icon=str(ICON_PATH),
        copyright="InsightUtil",
    )
]

setup(
    name="InsightUtil",
    version="1.1.0",
    description="Plataforma InsightUtil de monitoramento de rede e hosts em tempo real",
    author="InsightUtil",
    options={
        "build_exe": build_exe_options,
        "bdist_msi": bdist_msi_options,
    },
    executables=executables,
)
