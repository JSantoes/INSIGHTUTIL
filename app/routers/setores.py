from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.core.dependencies import get_current_user, require_papel
from app.core.tenant import assert_same_org, resolve_org_scope
from app.crud import setores as crud_setores
from app.models.models import Setor, Usuario
from app.services.database import get_db
from app.services.network_cidr import parse_cidr_block, resolver_cidr_setor

router = APIRouter(prefix="/api/v1/setores", tags=["Setores"])


def _serializar_setor(
    setor: Setor,
    total_hosts: int = 0,
    host_ids: list[int] | None = None,
    hosts_sincronizados: int | None = None,
) -> schemas.SetorResponse:
    cidr_info = None
    if setor.cidr_block:
        try:
            cidr_info = schemas.SetorCidrInfo(
                **parse_cidr_block(setor.cidr_block, capacidade_solicitada=setor.capacidade_hosts)
            )
        except ValueError:
            cidr_info = None

    return schemas.SetorResponse(
        id_setor=setor.id_setor,
        nome=setor.nome,
        descricao=setor.descricao,
        ativo=setor.ativo,
        criado_em=setor.criado_em,
        cidr_block=setor.cidr_block,
        capacidade_hosts=setor.capacidade_hosts,
        cidr_info=cidr_info,
        total_hosts=total_hosts,
        host_ids=host_ids or [],
        hosts_sincronizados=hosts_sincronizados,
    )


@router.post("/calcular-cidr", response_model=schemas.SetorCidrInfo)
async def calcular_cidr_preview(
    dados: schemas.SetorCidrPreviewRequest,
    current_user: Usuario = Depends(get_current_user),
):
    """Calcula e retorna os detalhes da sub-rede CIDR antes de salvar o setor."""
    try:
        cidr, _, info = resolver_cidr_setor(
            cidr_block=dados.cidr_block,
            ip_base=dados.ip_base,
            quantidade_dispositivos=dados.quantidade_dispositivos,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    if not cidr or not info:
        raise HTTPException(
            status_code=422,
            detail="Informe um CIDR válido ou IP base + quantidade de dispositivos.",
        )

    return schemas.SetorCidrInfo(**info)


@router.get("/", response_model=List[schemas.SetorResponse])
async def listar_setores(
    ativo: bool | None = None,
    id_org: int | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    org_scope = resolve_org_scope(current_user, id_org)
    setores = await crud_setores.get_setores(db, ativo=ativo, id_org=org_scope, skip=skip, limit=limit)
    contagens = await crud_setores.contar_hosts_por_setor_mapa(db, id_org=org_scope)
    host_ids_mapa = await crud_setores.listar_host_ids_por_setor_mapa(db, id_org=org_scope)
    return [
        _serializar_setor(
            s,
            total_hosts=contagens.get(s.id_setor, 0),
            host_ids=host_ids_mapa.get(s.id_setor, []),
        )
        for s in setores
    ]


@router.get("/{id_setor}", response_model=schemas.SetorResponse)
async def obter_setor(
    id_setor: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    setor = await crud_setores.get_setor_by_id(db, id_setor)
    if not setor:
        raise HTTPException(status_code=404, detail="Setor não encontrado")
    assert_same_org(current_user, setor.id_org, "Setor")
    total_hosts = await crud_setores.contar_hosts_ativos(db, id_setor)
    host_ids = await crud_setores.listar_host_ids_do_setor(db, id_setor)
    return _serializar_setor(setor, total_hosts=total_hosts, host_ids=host_ids)


@router.post("/", response_model=schemas.SetorResponse, status_code=201)
async def criar_setor(
    dados: schemas.SetorCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    existente = await crud_setores.get_setor_by_nome(db, dados.nome, id_org=current_user.id_org)
    if existente:
        raise HTTPException(status_code=409, detail="Nome de setor já existe nesta organização")

    try:
        cidr_resolvido, capacidade, _ = resolver_cidr_setor(
            cidr_block=dados.cidr_block,
            ip_base=dados.ip_base,
            quantidade_dispositivos=dados.quantidade_dispositivos,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    novo_setor = await crud_setores.create_setor(
        db,
        nome=dados.nome,
        descricao=dados.descricao,
        cidr_block=cidr_resolvido,
        capacidade_hosts=capacidade,
        id_org=current_user.id_org,
    )

    sincronizados = 0
    if novo_setor.cidr_block:
        sincronizados = await crud_setores.sincronizar_hosts_por_cidr(db, novo_setor)

    if dados.host_ids is not None:
        org_scope = resolve_org_scope(current_user)
        await crud_setores.vincular_hosts_ao_setor(
            db, novo_setor, dados.host_ids, org_scope=org_scope, substituir=False
        )

    host_ids = await crud_setores.listar_host_ids_do_setor(db, novo_setor.id_setor)
    return _serializar_setor(
        novo_setor,
        total_hosts=len(host_ids),
        host_ids=host_ids,
        hosts_sincronizados=sincronizados,
    )


@router.put("/{id_setor}", response_model=schemas.SetorResponse)
async def atualizar_setor(
    id_setor: int,
    dados: schemas.SetorUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    setor = await crud_setores.get_setor_by_id(db, id_setor)
    if not setor:
        raise HTTPException(status_code=404, detail="Setor não encontrado")
    assert_same_org(current_user, setor.id_org, "Setor")

    if dados.nome and dados.nome != setor.nome:
        existente = await crud_setores.get_setor_by_nome(db, dados.nome, id_org=setor.id_org)
        if existente:
            raise HTTPException(status_code=409, detail="Nome de setor já existe em outro setor")

    if dados.ativo is False and setor.ativo is True:
        qtd_hosts = await crud_setores.contar_hosts_ativos(db, id_setor)
        if qtd_hosts > 0:
            raise HTTPException(
                status_code=409,
                detail="Não é possível inativar setor com hosts vinculados",
            )

    campos: dict = {}
    if dados.nome is not None:
        campos["nome"] = dados.nome
    if dados.descricao is not None:
        campos["descricao"] = dados.descricao
    if dados.ativo is not None:
        campos["ativo"] = dados.ativo

    atualizou_cidr = False
    if dados.limpar_cidr:
        campos["cidr_block"] = None
        campos["capacidade_hosts"] = None
    elif dados.cidr_block is not None or dados.ip_base is not None or dados.quantidade_dispositivos is not None:
        try:
            cidr_resolvido, capacidade, _ = resolver_cidr_setor(
                cidr_block=dados.cidr_block,
                ip_base=dados.ip_base,
                quantidade_dispositivos=dados.quantidade_dispositivos,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
        campos["cidr_block"] = cidr_resolvido
        campos["capacidade_hosts"] = capacidade
        atualizou_cidr = bool(cidr_resolvido)

    setor_atualizado = await crud_setores.update_setor(db, setor, campos)

    sincronizados = None
    if atualizou_cidr and setor_atualizado.ativo:
        sincronizados = await crud_setores.sincronizar_hosts_por_cidr(db, setor_atualizado)

    if dados.host_ids is not None:
        org_scope = resolve_org_scope(current_user)
        await crud_setores.vincular_hosts_ao_setor(
            db, setor_atualizado, dados.host_ids, org_scope=org_scope, substituir=True
        )

    host_ids = await crud_setores.listar_host_ids_do_setor(db, id_setor)
    return _serializar_setor(
        setor_atualizado,
        total_hosts=len(host_ids),
        host_ids=host_ids,
        hosts_sincronizados=sincronizados,
    )


@router.post("/{id_setor}/sincronizar-hosts", response_model=schemas.SetorResponse)
async def sincronizar_hosts_setor(
    id_setor: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    setor = await crud_setores.get_setor_by_id(db, id_setor)
    if not setor:
        raise HTTPException(status_code=404, detail="Setor não encontrado")
    assert_same_org(current_user, setor.id_org, "Setor")
    if not setor.cidr_block:
        raise HTTPException(status_code=422, detail="Este setor não possui faixa CIDR configurada.")

    sincronizados = await crud_setores.sincronizar_hosts_por_cidr(db, setor)
    host_ids = await crud_setores.listar_host_ids_do_setor(db, id_setor)
    return _serializar_setor(setor, total_hosts=len(host_ids), host_ids=host_ids, hosts_sincronizados=sincronizados)
