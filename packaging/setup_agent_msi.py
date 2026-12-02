"""
Script cx_Freeze para gerar o instalador Windows MSI do Agente:
    installers/output/InsightUtil-Agente.msi
"""

from pathlib import Path
from cx_Freeze import Executable, setup

ROOT = Path(__file__).resolve().parents[1]
ICON_PATH = ROOT / "packaging" / "assets" / "insightutil.ico"
OUTPUT_DIR = ROOT / "installers" / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

include_files = [
    (str(ROOT / "app" / "services" / "agenteV0.2.py"), "app/services/agenteV0.2.py"),
    (str(ICON_PATH), "assets/insightutil.ico"),
]

default_cfg = ROOT / "packaging" / "default_config.json"
if default_cfg.is_file():
    include_files.append((str(default_cfg), "default_config.json"))

build_exe_options = {
    "build_exe": str(ROOT / "installers" / "build" / "agente"),
    "packages": [
        "psutil",
        "requests",
        "websocket",
        "cpuinfo",
        "dotenv",
        "tkinter",
        "urllib3",
        "certifi",
        "charset_normalizer",
        "idna",
        "ssl",
        "json",
        "logging",
        "socket",
        "platform",
        "threading",
    ],
    "excludes": [
        "fastapi",
        "starlette",
        "uvicorn",
        "sqlalchemy",
        "asyncpg",
        "psycopg2",
        "alembic",
        "pydantic",
        "jose",
        "bcrypt",
        "passlib",
        "PIL",
        "cx_Freeze",
        "setuptools",
        "pytest",
        "unittest",
    ],
    "include_files": include_files,
    "optimize": 1,
}

bdist_msi_options = {
    "upgrade_code": "{7B2D91E4-3C8A-4D62-B845-1F7E9A2C0002}",
    "add_to_path": False,
    "all_users": False,
    "install_icon": str(ICON_PATH),
    "initial_target_dir": r"[LocalAppDataFolder]\Programs\InsightUtil Agente",
    "product_name": "InsightUtil Agente",
    "output_name": "InsightUtil-Agente.msi",
    "dist_dir": str(OUTPUT_DIR),
    "launch_on_finish": True,
    "summary_data": {
        "author": "InsightUtil",
        "comments": "Agente Windows de telemetria em tempo real para o InsightUtil",
        "keywords": "InsightUtil;Agente;Monitoramento;Telemetria;NOC",
    },
}

# Usa shortcut_table do MSI para Menu Iniciar + Desktop sem duplicar o executavel
shortcut_table = [
    (
        "DesktopShortcut",
        "DesktopFolder",
        "InsightUtil Agente",
        "TARGETDIR",
        "[TARGETDIR]InsightUtilAgente.exe",
        None,
        "Configurar e executar o Agente InsightUtil",
        None,
        None,
        None,
        None,
        "TARGETDIR",
    ),
    (
        "StartMenuShortcut",
        "ProgramMenuFolder",
        "InsightUtil Agente",
        "TARGETDIR",
        "[TARGETDIR]InsightUtilAgente.exe",
        None,
        "Configurar e executar o Agente InsightUtil",
        None,
        None,
        None,
        None,
        "TARGETDIR",
    ),
]
bdist_msi_options["data"] = {"Shortcut": shortcut_table}

executables = [
    Executable(
        script=str(ROOT / "packaging" / "agent_launcher.py"),
        base="gui",
        target_name="InsightUtilAgente.exe",
        icon=str(ICON_PATH),
        copyright="InsightUtil",
    )
]

setup(
    name="InsightUtil Agente",
    version="1.0.0",
    description="Agente Windows de telemetria em tempo real do InsightUtil",
    author="InsightUtil",
    options={
        "build_exe": build_exe_options,
        "bdist_msi": bdist_msi_options,
    },
    executables=executables,
)
