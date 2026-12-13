from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.core.dependencies import get_current_user, require_agent_key, require_papel
from app.core.security_middleware import get_client_ip
from app.core.tenant import assert_same_org, resolve_org_scope
from app.crud import auditoria as crud_auditoria
from app.crud import dominios as crud_dominios
from app.crud import hosts as crud_hosts
from app.crud import setores as crud_setores
from app.models.models import AgentKey, Usuario
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/dominios-bloqueados", tags=["Domínios Bloqueados"])


@router.get("/agente/ativos")
async def listar_dominios_agente(
    db: AsyncSession = Depends(get_db),
    agent_key: AgentKey = Depends(require_agent_key),
):
    """Retorna os domínios bloqueados aplicáveis ao host autenticado (da mesma organização)."""
    host = await crud_hosts.get_host_by_id(db, agent_key.id_host)
    id_setor = host.id_setor if host else None
    id_org = host.id_org if host else None
    dominios = await crud_dominios.listar_dominios_ativos_para_setor(db, id_setor, id_org=id_org)
    return {"id_host": agent_key.id_host, "id_setor": id_setor, "dominios": dominios}


@router.get("/", response_model=list[schemas.DominioBloqueadoResponse])
async def listar_dominios_bloqueados(
    ativo: bool | None = Query(None),
    id_setor: int | None = Query(None),
    id_org: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    org_scope = resolve_org_scope(current_user, id_org)
    itens = await crud_dominios.listar_dominios(db, ativo=ativo, id_setor=id_setor, id_org=org_scope)
    return [schemas.DominioBloqueadoResponse(**item) for item in itens]


@router.post("/", response_model=schemas.DominioBloqueadoResponse, status_code=status.HTTP_201_CREATED)
async def criar_dominio_bloqueado(
    dados: schemas.DominioBloqueadoCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    try:
        dominio_norm = crud_dominios.normalizar_dominio(dados.dominio)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    existente = await crud_dominios.get_dominio_by_nome(db, dominio_norm, id_org=current_user.id_org)
    if existente:
        raise HTTPException(status_code=409, detail=f"Domínio '{dominio_norm}' já está cadastrado nesta organização.")

    setor_nome = None
    if dados.id_setor is not None:
        setor = await crud_setores.get_setor_by_id(db, dados.id_setor)
        if not setor:
            raise HTTPException(status_code=404, detail="Setor não encontrado")
        assert_same_org(current_user, setor.id_org, "Setor")
        setor_nome = setor.nome

    reg = await crud_dominios.criar_dominio(
        db,
        dominio=dominio_norm,
        motivo=(dados.motivo or "").strip() or None,
        id_setor=dados.id_setor,
        criado_por=current_user.id_user,
        id_org=current_user.id_org,
    )
    await crud_auditoria.registrar_auditoria(
        db,
        acao="dominio.bloquear",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso=f"dominio:{reg.id_dominio}",
        detalhes=f"Bloqueio adicionado para '{dominio_norm}'.",
        ip_origem=get_client_ip(request),
    )

    return schemas.DominioBloqueadoResponse(
        id_dominio=reg.id_dominio,
        dominio=reg.dominio,
        motivo=reg.motivo,
        id_setor=reg.id_setor,
        setor_nome=setor_nome,
        ativo=reg.ativo,
        criado_em=reg.criado_em,
        criado_por=reg.criado_por,
    )


@router.patch("/{id_dominio}", response_model=schemas.DominioBloqueadoResponse)
async def atualizar_dominio_bloqueado(
    id_dominio: int,
    dados: schemas.DominioBloqueadoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    reg = await crud_dominios.get_dominio_by_id(db, id_dominio)
    if not reg:
        raise HTTPException(status_code=404, detail="Domínio não encontrado")
    assert_same_org(current_user, reg.id_org, "Domínio")

    campos = dados.model_dump(exclude_unset=True)
    if "id_setor" in campos and campos["id_setor"] is not None:
        setor = await crud_setores.get_setor_by_id(db, campos["id_setor"])
        if not setor:
            raise HTTPException(status_code=404, detail="Setor não encontrado")
        assert_same_org(current_user, setor.id_org, "Setor")

    reg = await crud_dominios.atualizar_dominio(db, reg, campos)
    setor_nome = None
    if reg.id_setor is not None:
        s = await crud_setores.get_setor_by_id(db, reg.id_setor)
        setor_nome = s.nome if s else None

    return schemas.DominioBloqueadoResponse(
        id_dominio=reg.id_dominio,
        dominio=reg.dominio,
        motivo=reg.motivo,
        id_setor=reg.id_setor,
        setor_nome=setor_nome,
        ativo=reg.ativo,
        criado_em=reg.criado_em,
        criado_por=reg.criado_por,
    )


@router.delete("/{id_dominio}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_dominio_bloqueado(
    id_dominio: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    reg = await crud_dominios.get_dominio_by_id(db, id_dominio)
    if not reg:
        raise HTTPException(status_code=404, detail="Domínio não encontrado")
    assert_same_org(current_user, reg.id_org, "Domínio")
    dom_nome = reg.dominio
    await crud_dominios.deletar_dominio(db, reg)
    await crud_auditoria.registrar_auditoria(
        db,
        acao="dominio.remover",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso=f"dominio:{id_dominio}",
        detalhes=f"Bloqueio removido para '{dom_nome}'.",
        ip_origem=get_client_ip(request),
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
