import logging
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError
from app.models.models import Metrica
from app import schemas
from app.services.database import AsyncSessionLocal

# Configuração básica de log para não perdermos os erros que acontecem "no escuro"
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =====================================================================
# BACKGROUND TASK (Preparada para Produção com Sessão Independente)
# =====================================================================
async def salvar_metrica_db(metrica_data: schemas.MetricaCreate):
    # 1. Abre uma NOVA conexão exclusiva para esta tarefa em segundo plano
    async with AsyncSessionLocal() as db:
        try:
            nova_metrica = Metrica(
                id_host=metrica_data.id_host,
                tipo_metrica=metrica_data.tipo_metrica,
                valor=metrica_data.valor,
                unidade=metrica_data.unidade,
                data_coleta=datetime.now(timezone.utc)
            )
            db.add(nova_metrica)
            await db.commit()
            
        except IntegrityError:
            # 2. O banco rejeitou a gravação porque o id_host não existe na tabela hosts.
            # Capturamos o erro, cancelamos a transação e avisamos no terminal.
            await db.rollback()
            logger.error(f"Falha ao salvar: O Host ID {metrica_data.id_host} não está cadastrado no banco.")
            
        except Exception as e:
            # 3. Segurança extra: Background Tasks morrem em silêncio se der erro. 
            # Isso garante que a transação não fique travada consumindo RAM.
            await db.rollback()
            logger.error(f"Erro crítico e inesperado ao gravar métrica: {str(e)}")