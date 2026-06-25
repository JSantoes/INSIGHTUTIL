from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.models import Host
from app import schemas
from app.services.database import get_db

router = APIRouter(
    prefix="/api/v1/hosts",
    tags=["Hosts"]
)


@router.get("/", response_model=list[schemas.HostResponse])
async def listar_hosts(
    ativo: bool | None = Query(None, description="Filtra hosts ativos/inativos"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista hosts cadastrados (agentes que enviaram registro).

    - **ativo**: filtra por status (true/false). Se omitido, retorna todos.
    """
    query = select(Host).offset(skip).limit(limit)

    if ativo is not None:
        query = query.where(Host.ativo == ativo)

    query = query.order_by(Host.id_host.asc())
    resultado = await db.execute(query)
    return resultado.scalars().all()


@router.get("/{id_host}", response_model=schemas.HostResponse)
async def obter_host(
    id_host: int,
    db: AsyncSession = Depends(get_db)
):
    """Retorna os dados cadastrais de um host específico."""
    query = select(Host).where(Host.id_host == id_host)
    resultado = await db.execute(query)
    host = resultado.scalar_one_or_none()

    if host is None:
        raise HTTPException(status_code=404, detail=f"Host {id_host} não encontrado")
    return host


@router.post("/validar-mac")
async def validar_mac(
    payload: schemas.MacValidate,
    db: AsyncSession = Depends(get_db)
):
    """
    Valida se um MAC address já está cadastrado no banco.

    Usado pelos agentes v0.2+ para auto-descoberta de identidade:
    - 200 + dados do host se o MAC já existe (reatribui o id_host)
    - 404 se não encontrado (agente deve registrar como novo)
    """
    query = select(Host).where(Host.mac_address == payload.mac_address)
    resultado = await db.execute(query)
    host = resultado.scalar_one_or_none()

    if host is None:
        raise HTTPException(
            status_code=404,
            detail="MAC address não cadastrado. Registre o host."
        )

    return {
        "id_host": host.id_host,
        "nome": host.nome,
        "mac_address": host.mac_address,
        "ativo": host.ativo
    }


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