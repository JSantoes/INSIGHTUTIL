"""
InsightUtil — Aplicação principal

Inicializa o FastAPI, configura middlewares e registra os routers.
"""
import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from app.services.database import check_db_connection, engine
from app.routers import alertas, dominios, hosts, metricas, relatorios, setores, websocket
from app.services.Auth.auth_router import router as auth_router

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
    if not await check_db_connection():  # ← await agora
        raise RuntimeError("Startup abortado: banco de dados inacessível.")
    logger.info("Conexão com o PostgreSQL estabelecida.")
    yield
    await engine.dispose()  # ← await agora, engine async suporta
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

# ── Routers ────────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(metricas.router)
app.include_router(hosts.router)
app.include_router(setores.router)
app.include_router(alertas.router)
app.include_router(dominios.router)
app.include_router(relatorios.router)
app.include_router(websocket.router)