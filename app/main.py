"""
InsightUtil — Aplicação principal

Inicializa o FastAPI, configura middlewares, registra os routers e, quando o
build compilado do frontend (dist/) está presente, serve a SPA diretamente.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.runtime_paths import get_dist_dir, load_app_env

load_app_env()

from app.routers import alertas, dominios, downloads, hosts, metricas, relatorios, setores, websocket
from app.services.Auth.auth_router import router as auth_router
from app.services.database import check_db_connection, engine

logger = logging.getLogger(__name__)

# ── Variáveis de ambiente ──────────────────────────────────────────────────
_ENV = os.getenv("ENV", "development")

if _ENV == "production":
    _raw_origins = os.getenv("ALLOWED_ORIGINS_PROD") or os.getenv("ALLOWED_ORIGINS", "")
else:
    _raw_origins = os.getenv("ALLOWED_ORIGINS_DEV") or os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")

ALLOWED_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

# ── Lifespan ───────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando InsightUtil API...")
    if not await check_db_connection():
        raise RuntimeError("Startup abortado: banco de dados inacessível.")
    logger.info("Conexão com o PostgreSQL estabelecida.")
    yield
    await engine.dispose()
    logger.info("Conexões com o banco encerradas.")

# ── Aplicação ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="InsightUtil API",
    description="API para monitoramento de sistema em tempo real",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if _ENV != "production" else None,
    redoc_url="/redoc" if _ENV != "production" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Agent-Key", "X-Admin-Bootstrap-Key"],
)


@app.get("/api/v1/health", tags=["Sistema"])
async def health_check():
    return {"status": "ok", "version": "1.0.0"}


# ── Routers ────────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(metricas.router)
app.include_router(hosts.router)
app.include_router(setores.router)
app.include_router(alertas.router)
app.include_router(dominios.router)
app.include_router(downloads.router)
app.include_router(relatorios.router)
app.include_router(websocket.router)

# ── Frontend compilado (SPA) para instância standalone/MSI ─────────────────
_DIST_DIR = get_dist_dir()
_INDEX_HTML = _DIST_DIR / "index.html"
_RESERVED_PREFIXES = ("api/", "auth/", "ws/", "docs", "redoc", "openapi.json")

if _INDEX_HTML.is_file():
    _ASSETS_DIR = _DIST_DIR / "assets"
    if _ASSETS_DIR.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        clean_path = full_path.lstrip("/")
        if any(clean_path == p or clean_path.startswith(p) for p in _RESERVED_PREFIXES):
            raise HTTPException(status_code=404, detail="Endpoint não encontrado")
        if clean_path:
            candidate = (_DIST_DIR / clean_path).resolve()
            try:
                candidate.relative_to(_DIST_DIR.resolve())
                if candidate.is_file():
                    return FileResponse(str(candidate))
            except ValueError:
                pass
        return FileResponse(str(_INDEX_HTML))
