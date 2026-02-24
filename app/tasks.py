from fastapi import FastAPI, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel
from app import models, schemas
from app.database import get_db

app = FastAPI(title="InsightUtil API")

# Esquema Pydantic para validar o JSON que chega do agente (ex: psutil)
class MetricaCreate(BaseModel):
    id_host: int
    tipo_metrica: str
    valor: float
    unidade: str

# Função que fará o trabalho pesado nos bastidores
async def salvar_metrica_db(metrica_data: MetricaCreate, db: AsyncSession):
    nova_metrica = models.Metrica(
        id_host=metrica_data.id_host,
        tipo_metrica=metrica_data.tipo_metrica,
        valor=metrica_data.valor,
        unidade=metrica_data.unidade
    )
    db.add(nova_metrica)
    await db.commit()

@app.post("/api/v1/metricas")
async def registrar_metrica(
    metrica: MetricaCreate, 
    background_tasks: BackgroundTasks, 
    db: AsyncSession = Depends(get_db)
):
    # 1. (Opcional) Verifica se o host existe antes de enfileirar a métrica
    query = select(models.Host).where(models.Host.id_host == metrica.id_host)
    resultado = await db.execute(query)
    host_existe = resultado.scalar_one_or_none()

    if not host_existe:
        raise HTTPException(status_code=404, detail="Host não encontrado.")

    # 2. Joga a inserção no banco para segundo plano
    background_tasks.add_task(salvar_metrica_db, metrica, db)

    # 3. Responde imediatamente ao script cliente
    return {"status": "sucesso", "mensagem": "Métrica enfileirada para gravação."}