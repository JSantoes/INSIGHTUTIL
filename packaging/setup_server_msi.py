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

from pathlib import Path
from cx_Freeze import Executable, setup

ROOT = Path(__file__).resolve().parents[1]
ICON_PATH = ROOT / "packaging" / "assets" / "insightutil.ico"
OUTPUT_DIR = ROOT / "installers" / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

include_files = [
    (str(ROOT / "dist"), "dist"),
    (str(ROOT / "alembic.ini"), "alembic.ini"),
    (str(ROOT / "alembic"), "alembic"),
    (str(ROOT / "app" / "services" / "agenteV0.2.py"), "app/services/agenteV0.2.py"),
    (str(ICON_PATH), "assets/insightutil.ico"),
]

agent_msi = OUTPUT_DIR / "InsightUtil-Agente.msi"
if agent_msi.is_file():
    include_files.append((str(agent_msi), "installers/InsightUtil-Agente.msi"))

build_exe_options = {
    "build_exe": str(ROOT / "installers" / "build" / "server"),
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
        "cpuinfo",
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
    version="1.0.0",
    description="Plataforma InsightUtil de monitoramento de rede e hosts em tempo real",
    author="InsightUtil",
    options={
        "build_exe": build_exe_options,
        "bdist_msi": bdist_msi_options,
    },
    executables=executables,
)
