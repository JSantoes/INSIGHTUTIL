from fastapi import APIRouter, BackgroundTasks

# Ajuste os imports conforme a sua estrutura de pastas
from app import schemas, tasks

# Criamos o router com um prefixo. 
# Assim, todas as rotas aqui dentro já começam com /api/v1/metricas automaticamente.
router = APIRouter(
    prefix="/api/v1/metricas",
    tags=["Métricas"]
)

@router.post("/")
async def registrar_metrica(
    metrica: schemas.MetricaCreate, 
    background_tasks: BackgroundTasks
):
    # 1. Enfileira a métrica para processamento em background
    # A validação do host acontece automaticamente no banco (FK constraint)
    # Erros são capturados e logados na função assíncrona
    background_tasks.add_task(tasks.salvar_metrica_db, metrica)

    # 2. Responde imediatamente ao cliente
    return {"status": "sucesso", "mensagem": "Métrica enfileirada para gravação segura."}