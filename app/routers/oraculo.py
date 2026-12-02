"""
InsightUtil — Módulo Oráculo (Visão Global de Instâncias — Pré-Lançamento)

⚠️ REMOVÍVEL NO LANÇAMENTO OFICIAL:
Defina ENABLE_ORACLE_MODE=false no .env (ou remova este router) para desativar
completamente a visão global entre organizações e garantir privacidade estrita.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.security_middleware import get_client_ip
from app.core.tenant import is_oracle, is_oracle_mode_enabled
from app.crud import auditoria as crud_auditoria
from app.crud import hosts as crud_hosts
from app.crud import metricas as crud_metricas
from app.crud import organizacoes as crud_orgs
from app.models.enums import AlertaStatusEnum
from app.models.models import Alerta, Host, Setor, Usuario
from app.services.database import get_db
from app.services.websocket_manager import manager

router = APIRouter(prefix="/api/v1/oraculo", tags=["Oráculo (Gestor Global)"])


async def require_oraculo(
    current_user: Usuario = Depends(get_current_user),
) -> Usuario:
    if not is_oracle_mode_enabled():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Módulo Oráculo desativado nesta instância.",
        )
    if not is_oracle(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso exclusivo do perfil Oráculo (Gestor Global).",
        )
    return current_user


def _segundos_desde(ts: datetime | None, agora_utc: datetime, agora_local: datetime) -> float | None:
    if ts is None:
        return None
    if ts.tzinfo is not None:
        return max((agora_utc - ts.astimezone(timezone.utc)).total_seconds(), 0.0)
    return max((agora_local - ts).total_seconds(), 0.0)


@router.get("/status")
async def status_modulo_oraculo(
    current_user: Usuario = Depends(get_current_user),
):
    return {
        "modulo_ativo": is_oracle_mode_enabled(),
        "usuario_oraculo": is_oracle(current_user),
        "papel": current_user.papel,
    }


@router.get("/instancias")
async def listar_instancias_globais(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_oraculo),
):
    """Visão global de todas as organizações/instâncias instaladas e hosts conectados."""
    agora_utc = datetime.now(timezone.utc)
    agora_local = datetime.now()

    orgs = await crud_orgs.listar_organizacoes(db)
    ws_snapshot = manager.get_active_snapshot()

    # Usuários por organização
    users_rows = (await db.execute(select(Usuario).order_by(Usuario.id_user.asc()))).scalars().all()
    users_por_org: dict[int | None, list[Usuario]] = {}
    for u in users_rows:
        users_por_org.setdefault(u.id_org, []).append(u)

    # Setores por organização
    setores_rows = (
        await db.execute(select(Setor.id_org, func.count(Setor.id_setor)).group_by(Setor.id_org))
    ).all()
    setores_count = {row[0]: int(row[1]) for row in setores_rows}

    # Alertas ativos por organização
    alertas_rows = (
        await db.execute(
            select(Host.id_org, func.count(Alerta.id_alerta))
            .join(Host, Host.id_host == Alerta.id_host)
            .where(Alerta.status == AlertaStatusEnum.ativo)
            .group_by(Host.id_org)
        )
    ).all()
    alertas_count = {row[0]: int(row[1]) for row in alertas_rows}

    # Hosts + últimas métricas
    todos_hosts = await crud_hosts.get_hosts(db, limit=5000)
    ultimas_db = await crud_metricas.get_ultimas_metricas_todos_hosts(db)
    db_last_seen: dict[int, datetime] = {}
    for m in ultimas_db:
        prev = db_last_seen.get(m.id_host)
        if m.data_coleta and (prev is None or m.data_coleta > prev):
            db_last_seen[m.id_host] = m.data_coleta

    hosts_por_org: dict[int | None, list[dict]] = {}
    global_online = global_warning = global_offline = 0

    for h in todos_hosts:
        ws_meta = ws_snapshot.get(h.id_host)
        ws_on = ws_meta is not None
        last_seen = ws_meta["last_seen"] if ws_meta and ws_meta.get("last_seen") else db_last_seen.get(h.id_host)
        diff = _segundos_desde(last_seen, agora_utc, agora_local)

        if ws_on or (diff is not None and diff < 30):
            st = "online"
            global_online += 1
        elif diff is not None and diff < 120:
            st = "warning"
            global_warning += 1
        else:
            st = "offline"
            global_offline += 1

        hosts_por_org.setdefault(h.id_org, []).append(
            {
                "id_host": h.id_host,
                "nome": h.nome,
                "ip": str(h.ip),
                "sistema_operacional": h.sistema_operacional,
                "status": st,
                "ws_conectado": ws_on,
                "ultima_coleta": last_seen.isoformat() if last_seen else None,
            }
        )

    instancias = []
    for org in orgs:
        org_users = users_por_org.get(org.id_org, [])
        owner = next((u for u in org_users if u.papel in ("admin", "oraculo")), org_users[0] if org_users else None)
        org_hosts = hosts_por_org.get(org.id_org, [])
        on_c = sum(1 for h in org_hosts if h["status"] == "online")
        warn_c = sum(1 for h in org_hosts if h["status"] == "warning")
        off_c = len(org_hosts) - on_c - warn_c

        instancias.append(
            {
                "id_org": org.id_org,
                "nome": org.nome,
                "slug": org.slug,
                "origem_instalacao": org.origem_instalacao or "web",
                "versao_app": org.versao_app or "1.0.0",
                "ativo": org.ativo,
                "criado_em": org.criado_em.isoformat() if org.criado_em else None,
                "ultima_atividade": org.ultima_atividade.isoformat() if org.ultima_atividade else None,
                "enrollment_key_prefix": org.enrollment_key_prefix,
                "responsavel_nome": owner.nome if owner else "—",
                "responsavel_email": owner.email if owner else "—",
                "responsavel_papel": owner.papel if owner else "—",
                "total_usuarios": len(org_users),
                "total_setores": setores_count.get(org.id_org, 0),
                "total_hosts": len(org_hosts),
                "hosts_online": on_c,
                "hosts_warning": warn_c,
                "hosts_offline": off_c,
                "alertas_ativos": alertas_count.get(org.id_org, 0),
                "conectada": on_c > 0,
                "hosts": org_hosts[:25],
            }
        )

    await crud_auditoria.registrar_auditoria(
        db,
        acao="oraculo.consultar_instancias",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso="organizacoes",
        detalhes=f"Consulta global de {len(instancias)} instância(s).",
        ip_origem=get_client_ip(request),
    )

    return {
        "aviso_privacidade": (
            "Modo Oráculo (Pré-Lançamento): visibilidade global ativa via ENABLE_ORACLE_MODE=true. "
            "Desative antes do lançamento oficial para conformidade estrita de isolamento entre clientes."
        ),
        "resumo": {
            "total_instancias": len(instancias),
            "instancias_conectadas": sum(1 for i in instancias if i["conectada"]),
            "total_usuarios": len(users_rows),
            "total_hosts": len(todos_hosts),
            "hosts_online": global_online,
            "hosts_warning": global_warning,
            "hosts_offline": global_offline,
            "alertas_ativos_global": sum(alertas_count.values()),
        },
        "instancias": instancias,
    }


@router.get("/auditoria")
async def auditoria_global(
    limit: int = Query(100, ge=1, le=500),
    id_org: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_oraculo),
):
    return await crud_auditoria.listar_auditoria(db, id_org=id_org, limit=limit)
