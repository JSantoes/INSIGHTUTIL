from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

# Ajuste os imports conforme a sua estrutura de pastas
from app import models, schemas, tasks
from app.database import get_db

# Criamos o router com um prefixo. 
# Assim, todas as rotas aqui dentro já começam com /api/v1/metricas automaticamente.
router = APIRouter(
    prefix="/api/v1/metricas",
    tags=["Métricas"]
)

@router.post("/")
async def registrar_metrica(
    metrica: schemas.MetricaCreate, 
    background_tasks: BackgroundTasks, 
    db: AsyncSession = Depends(get_db)
):
    # 1. Verifica se o host existe
    query = select(models.Host.id_host).where(models.Host.id_host == metrica.id_host)
    resultado = await db.execute(query)
    host_existe = resultado.scalar_one_or_none()

    if not host_existe:
        raise HTTPException(status_code=404, detail="Host não encontrado.")

    # 2. Envia para o background task gravar no banco
    background_tasks.add_task(tasks.salvar_metrica_db, metrica, db)

    return {"status": "sucesso", "mensagem": "Métrica aceita e processando."}