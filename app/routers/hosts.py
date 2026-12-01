from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.core.dependencies import (
    get_current_user,
    require_bootstrap_key,
    require_bootstrap_or_agent_key,
    require_papel,
)
from app.crud import hosts as crud_hosts
from app.models.models import AgentKey, Usuario
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/hosts", tags=["Hosts"])

@router.get("/", response_model=list[schemas.HostResponse])
async def listar_hosts(
    ativo: bool | None = Query(None),
    id_setor: int | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await crud_hosts.get_hosts(db, ativo, id_setor, skip, limit)

@router.patch("/{id_host}/setor", response_model=schemas.HostResponse)
async def atualizar_setor_host(
    id_host: int,
    dados: schemas.HostSetorUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    host = await crud_hosts.get_host_by_id(db, id_host)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    
    if dados.id_setor is not None:
        from app.crud.setores import get_setor_by_id
        setor = await get_setor_by_id(db, dados.id_setor)
        if not setor:
            raise HTTPException(status_code=404, detail="Setor não encontrado")
        if not setor.ativo:
            raise HTTPException(status_code=422, detail="Não é possível associar host a um setor inativo")
            
    return await crud_hosts.atribuir_setor(db, host, dados.id_setor)

@router.get("/validar-mac")
async def validar_mac(
    mac_address: str,
    db: AsyncSession = Depends(get_db),
    auth_cred: AgentKey | str = Depends(require_bootstrap_or_agent_key),
):
    host = await crud_hosts.get_host_by_mac(db, mac_address)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    if isinstance(auth_cred, AgentKey) and auth_cred.id_host != host.id_host:
        raise HTTPException(status_code=401, detail="X-Agent-Key não pertence a este host")
    return {
        "id_host": host.id_host,
        "nome": host.nome,
        "mac_address": host.mac_address,
        "ativo": host.ativo,
    }

@router.get("/{id_host}", response_model=schemas.HostResponse)
async def obter_host(
    id_host: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    host = await crud_hosts.get_host_by_id(db, id_host)
    if host is None:
        raise HTTPException(status_code=404, detail=f"Host {id_host} não encontrado")
    return host

@router.post("/registrar")
async def registrar_host(
    host_data: schemas.HostCreate,
    db: AsyncSession = Depends(get_db),
    bootstrap_key: str = Depends(require_bootstrap_key),
):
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
async def criar_host(
    host: schemas.HostCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin")),
):
    try:
        host_existente = await crud_hosts.get_host_by_mac(db, host.mac_address)
        if host_existente:
            return host_existente

        return await crud_hosts.create_host(db, host)

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao criar host: {str(e)}")   

