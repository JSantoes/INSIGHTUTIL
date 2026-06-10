from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.models import Host
from app import schemas
from app.services.database import get_db

router = APIRouter(
    prefix="/api/v1/hosts",
    tags=["Hosts"]
)

@router.post("/registrar")
async def registrar_host(
    host_data: schemas.HostCreate, 
    db: AsyncSession = Depends(get_db)
):
    try:
        # 1. Verifica se já existe um host com este MAC para evitar duplicados
        query = select(Host).where(Host.mac_address == host_data.mac_address)
        resultado = await db.execute(query)
        host_existente = resultado.scalar_one_or_none()

        if host_existente:
            # Se já existe, apenas devolvemos o ID que ele já tinha
            return {"mensagem": "Host já conhecido", "id_host": host_existente.id_host}

        # 2. Se é novo, registramos na base de dados
        novo_host = Host(
            nome=host_data.nome,
            ip=host_data.ip,
            sistema_operacional=host_data.sistema_operacional,
            ram_total_gb=host_data.ram_total_gb,
            cpu_modelo=host_data.cpu_modelo,
            cpu_nucleos=host_data.cpu_nucleos,
            armazenamento_total_gb=host_data.armazenamento_total_gb,
            gpu_modelo=host_data.gpu_modelo,
            mac_address=host_data.mac_address
        )
        db.add(novo_host)
        await db.commit()      
        await db.refresh(novo_host)

        # 3. Devolvemos o ID oficial para o agente guardar
        return {"mensagem": "Host registado com sucesso", "id_host": novo_host.id_host}
    
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao registar host: {str(e)}")


@router.post("/", response_model=schemas.HostResponse)
async def criar_host(
    host: schemas.HostCreate, 
    db: AsyncSession = Depends(get_db)
):
    try:
        # Verifica se já existe um host com este MAC para evitar duplicados
        query = select(Host).where(Host.mac_address == host.mac_address)
        resultado = await db.execute(query)
        host_existente = resultado.scalar_one_or_none()

        if host_existente:
            # Se já existe, retorna o host existente
            return host_existente
        
        # Se é novo, cria o host
        novo_host = Host(**host.model_dump())
        db.add(novo_host)
        await db.commit()
        await db.refresh(novo_host)
        
        return novo_host
    
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao criar host: {str(e)}")