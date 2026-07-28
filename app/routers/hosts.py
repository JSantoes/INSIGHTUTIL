from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.crud import hosts as crud_hosts
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/hosts", tags=["Hosts"])

@router.get("/validar-mac")
async def validar_mac(mac_address: str, db: AsyncSession = Depends(get_db)):
    host = await crud_hosts.get_host_by_mac(db, mac_address)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    return {"id_host": host.id_host}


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
async def registrar_host(host_data: schemas.HostCreate, db: AsyncSession = Depends(get_db)):
    try:
        host_existente = await crud_hosts.get_host_by_mac(db, host_data.mac_address)
        if host_existente:
            return {"mensagem": "Host já conhecido", "id_host": host_existente.id_host}

        novo_host = await crud_hosts.create_host(db, host_data)
        return {"mensagem": "Host registado com sucesso", "id_host": novo_host.id_host}

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao registar host: {str(e)}")


@router.post("/", response_model=schemas.HostResponse)
async def criar_host(host: schemas.HostCreate, db: AsyncSession = Depends(get_db)):
    try:
        host_existente = await crud_hosts.get_host_by_mac(db, host.mac_address)
        if host_existente:
            return host_existente

        return await crud_hosts.create_host(db, host)

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao criar host: {str(e)}")
    
