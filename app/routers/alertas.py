from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.core.dependencies import get_current_user, require_papel
from app.core.tenant import assert_same_org, resolve_org_scope
from app.crud import alertas as crud_alertas
from app.crud import hosts as crud_hosts
from app.models.enums import AlertaNivelEnum, AlertaStatusEnum
from app.models.models import Usuario
from app.services.alert_engine import atualizar_limiares, obter_limiares
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/alertas", tags=["Alertas"])


class AlertasLimiaresUpdate(BaseModel):
    cpu_threshold: float | None = Field(default=None, ge=1, le=98)
    memory_threshold: float | None = Field(default=None, ge=1, le=98)
    disk_threshold: float | None = Field(default=None, ge=1, le=98)


@router.get("/limiares")
async def get_limiares_alertas(
    current_user: Usuario = Depends(get_current_user),
):
    return obter_limiares()


@router.put("/limiares")
async def put_limiares_alertas(
    dados: AlertasLimiaresUpdate,
    current_user: Usuario = Depends(require_papel("admin", "analista")),
):
    return atualizar_limiares(
        cpu_threshold=dados.cpu_threshold,
        memory_threshold=dados.memory_threshold,
        disk_threshold=dados.disk_threshold,
    )


@router.get("/resumo", response_model=schemas.AlertaResumoResponse)
async def resumo_alertas(
    id_org: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Resumo em tempo real para o sino de notificações da TopBar."""
    org_scope = resolve_org_scope(current_user, id_org)
    ativos = await crud_alertas.listar_alertas_detalhados(
        db,
        id_user=current_user.id_user,
        status=AlertaStatusEnum.ativo,
        id_org=org_scope,
        limit=100,
    )
    criticos = sum(1 for a in ativos if a["nivel"] == AlertaNivelEnum.critico)
    avisos = sum(1 for a in ativos if a["nivel"] == AlertaNivelEnum.aviso)
    info = sum(1 for a in ativos if a["nivel"] == AlertaNivelEnum.info)
    nao_lidos = sum(1 for a in ativos if not a["lido"])

    return schemas.AlertaResumoResponse(
        total_ativos=len(ativos),
        criticos=criticos,
        avisos=avisos,
        info=info,
        nao_lidos=nao_lidos,
        recentes=[schemas.AlertaDetalhadoResponse(**a) for a in ativos[:8]],
    )


@router.get("/", response_model=list[schemas.AlertaDetalhadoResponse])
async def listar_alertas(
    status: AlertaStatusEnum | None = Query(None),
    nivel: AlertaNivelEnum | None = Query(None),
    id_host: int | None = Query(None),
    id_setor: int | None = Query(None),
    id_org: int | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    org_scope = resolve_org_scope(current_user, id_org)
    itens = await crud_alertas.listar_alertas_detalhados(
        db,
        id_user=current_user.id_user,
        status=status,
        nivel=nivel,
        id_host=id_host,
        id_setor=id_setor,
        id_org=org_scope,
        limit=limit,
    )
    return [schemas.AlertaDetalhadoResponse(**a) for a in itens]


@router.patch("/{id_alerta}/status", response_model=schemas.AlertaResponse)
async def alterar_status_alerta(
    id_alerta: int,
    dados: schemas.AlertaStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    alerta = await crud_alertas.get_alerta_by_id(db, id_alerta)
    if not alerta:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
    host = await crud_hosts.get_host_by_id(db, alerta.id_host)
    if host:
        assert_same_org(current_user, host.id_org, "Alerta")
    return await crud_alertas.atualizar_status_alerta(db, alerta, dados.status)


@router.post("/{id_alerta}/ler")
async def marcar_alerta_como_lido(
    id_alerta: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    alerta = await crud_alertas.get_alerta_by_id(db, id_alerta)
    if not alerta:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
    host = await crud_hosts.get_host_by_id(db, alerta.id_host)
    if host:
        assert_same_org(current_user, host.id_org, "Alerta")
    await crud_alertas.marcar_alerta_lido(db, current_user.id_user, id_alerta)
    return {"status": "ok", "id_alerta": id_alerta, "lido": True}


@router.post("/ler-todos")
async def marcar_todos_lidos(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    org_scope = resolve_org_scope(current_user)
    qtd = await crud_alertas.marcar_todos_ativos_lidos(db, current_user.id_user, id_org=org_scope)
    return {"status": "ok", "marcados": qtd}
