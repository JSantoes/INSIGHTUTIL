"""
InsightUtil — Aplicação principal (OWASP Hardened + Multi-Tenant + SPA Standalone + Render Ready)
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.runtime_paths import get_dist_dir, load_app_env
from app.core.security_middleware import (
    RateLimitMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)

load_app_env()

from app.routers import (
    alertas,
    dominios,
    downloads,
    hosts,
    lgpd,
    metricas,
    oraculo,
    relatorios,
    setores,
    usuarios,
    websocket,
)
from sqlalchemy import func, select
from app.core.tenant import get_oracle_email, is_oracle_mode_enabled
from app.models.models import Usuario
from app.services.Auth.auth_router import router as auth_router
from app.services.database import AsyncSessionLocal, check_db_connection, engine

logger = logging.getLogger(__name__)

# ── Variáveis de ambiente ──────────────────────────────────────────────────
_ENV = os.getenv("ENV", "development")

if _ENV == "production":
    _raw_origins = os.getenv("ALLOWED_ORIGINS_PROD") or os.getenv("ALLOWED_ORIGINS", "")
else:
    _raw_origins = os.getenv("ALLOWED_ORIGINS_DEV") or os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")

ALLOWED_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

# Suporte automático à URL pública do Render (RENDER_EXTERNAL_URL)
_render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
if _render_url and _render_url not in ALLOWED_ORIGINS:
    ALLOWED_ORIGINS.append(_render_url)


async def _sincronizar_oraculo_startup() -> None:
    """Promove automaticamente o usuário Oráculo no boot quando ENABLE_ORACLE_MODE=true."""
    if not is_oracle_mode_enabled():
        return
    oracle_email = get_oracle_email()
    try:
        async with AsyncSessionLocal() as db:
            if oracle_email:
                alvo = (
                    await db.execute(select(Usuario).where(func.lower(Usuario.email) == oracle_email))
                ).scalar_one_or_none()
                if alvo and alvo.papel != "oraculo":
                    alvo.papel = "oraculo"
                    db.add(alvo)
                    await db.commit()
                    logger.info("Perfil Oráculo aplicado automaticamente para %s.", alvo.email)
                elif alvo:
                    logger.info("Perfil Oráculo já ativo para %s.", alvo.email)
                else:
                    logger.info("ORACLE_EMAIL='%s' configurado (aguardando cadastro desse e-mail).", oracle_email)
            else:
                total_oraculos = (
                    await db.execute(select(func.count(Usuario.id_user)).where(Usuario.papel == "oraculo"))
                ).scalar() or 0
                if total_oraculos == 0:
                    primeiro = (
                        await db.execute(
                            select(Usuario)
                            .where(Usuario.papel == "admin", Usuario.ativo.is_(True))
                            .order_by(Usuario.id_user.asc())
                            .limit(1)
                        )
                    ).scalar_one_or_none()
                    if primeiro:
                        primeiro.papel = "oraculo"
                        db.add(primeiro)
                        await db.commit()
                        logger.info("Perfil Oráculo aplicado ao primeiro admin (%s).", primeiro.email)
    except Exception as exc:
        logger.warning("Aviso ao sincronizar perfil Oráculo no startup: %s", exc)


# ── Lifespan ───────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando InsightUtil API (env=%s)...", _ENV)
    if not await check_db_connection():
        raise RuntimeError("Startup abortado: banco de dados inacessível.")
    logger.info("Conexão com o PostgreSQL estabelecida.")
    await _sincronizar_oraculo_startup()
    yield
    await engine.dispose()
    logger.info("Conexões com o banco encerradas.")


# ── Aplicação ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="InsightUtil API",
    description="Plataforma multi-tenant de monitoramento de rede e telemetria em tempo real",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if _ENV != "production" else None,
    redoc_url="/redoc" if _ENV != "production" else None,
)

# ── Middlewares (OWASP + Escalabilidade) ──────────────────────────────────
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestSizeLimitMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Agent-Key", "X-Admin-Bootstrap-Key"],
)


# OWASP A05: Nunca vazar stack traces ou detalhes internos em respostas 500
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Erro interno não tratado em %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno no servidor. Tente novamente ou contate o administrador."},
    )


@app.api_route("/api/v1/health", methods=["GET", "HEAD"], tags=["Sistema"])
async def health_check(request: Request):
    if request.method == "HEAD":
        return Response(status_code=200)
    return {"status": "ok", "version": "1.1.0"}


# ── Routers ────────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(metricas.router)
app.include_router(hosts.router)
app.include_router(setores.router)
app.include_router(alertas.router)
app.include_router(dominios.router)
app.include_router(downloads.router)
app.include_router(relatorios.router)
app.include_router(usuarios.router)
app.include_router(lgpd.router)
app.include_router(oraculo.router)
app.include_router(websocket.router)

# ── Frontend compilado (SPA) para instância standalone/MSI e Render ────────
_DIST_DIR = get_dist_dir()
_INDEX_HTML = _DIST_DIR / "index.html"
_RESERVED_PREFIXES = ("api/", "auth/", "ws/", "docs", "redoc", "openapi.json")

if _INDEX_HTML.is_file():
    _ASSETS_DIR = _DIST_DIR / "assets"
    if _ASSETS_DIR.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="frontend-assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def serve_spa(full_path: str, request: Request):
        clean_path = full_path.lstrip("/")
        if any(clean_path == p or clean_path.startswith(p) for p in _RESERVED_PREFIXES):
            raise HTTPException(status_code=404, detail="Endpoint não encontrado")
        if request.method == "HEAD":
            return Response(status_code=200)
        if clean_path:
            candidate = (_DIST_DIR / clean_path).resolve()
            try:
                candidate.relative_to(_DIST_DIR.resolve())
                if candidate.is_file():
                    return FileResponse(str(candidate))
            except ValueError:
                pass
        return FileResponse(str(_INDEX_HTML))
