from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

# Importações dos seus arquivos
from app.database import engine 
from app.routers import system, metricas, hosts # <-- 1. Importe o 'metricas' aqui

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        print("\n✅ Conexão com o PostgreSQL estabelecida com sucesso!\n")
    except Exception as e:
        print(f"\n❌ Erro crítico ao conectar no banco de dados: {e}\n")
    yield 
    await engine.dispose()
    print("\n🛑 Conexões com o banco encerradas.")

app = FastAPI(
    title="InsightUtil API",
    description="API para monitoramento de sistema em tempo real",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Avise o FastAPI para ler essas rotas
app.include_router(system.router)
app.include_router(metricas.router)
app.include_router(hosts.router) # <-- Adicione esta linha!