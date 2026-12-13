from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.core.dependencies import get_current_user
from app.core.tenant import resolve_org_scope
from app.crud import alertas as crud_alertas
from app.crud import hosts as crud_hosts
from app.crud import metricas as crud_metricas
from app.crud import setores as crud_setores
from app.models.enums import AlertaNivelEnum, AlertaStatusEnum, TipoMetricaEnum
from app.models.models import DominioBloqueado, Host, Metrica, Usuario
from app.services.database import get_db
from app.services.websocket_manager import manager

router = APIRouter(prefix="/api/v1/relatorios", tags=["Relatórios"])

TODAS_METRICAS = [
    TipoMetricaEnum.cpu_uso.value,
    TipoMetricaEnum.ram_uso.value,
    TipoMetricaEnum.disco_uso.value,
    TipoMetricaEnum.processos_total.value,
    TipoMetricaEnum.rede_download.value,
    TipoMetricaEnum.rede_upload.value,
]

PERIODO_DELTAS = {
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}


def _strip_tz(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone().replace(tzinfo=None)
    return dt


def _resolver_periodo(
    periodo: str,
    desde: datetime | None,
    ate: datetime | None,
) -> tuple[str, datetime, datetime]:
    agora = datetime.now()
    fim = _strip_tz(ate) if ate else agora
    if periodo == "custom" and desde:
        inicio = _strip_tz(desde)
    else:
        delta = PERIODO_DELTAS.get(periodo, timedelta(hours=24))
        inicio = fim - delta
    if inicio > fim:
        inicio, fim = fim, inicio
    return periodo, inicio, fim


def _segundos_desde(ts: datetime | None, agora_utc: datetime, agora_local: datetime) -> float | None:
    if ts is None:
        return None
    if ts.tzinfo is not None:
        return max((agora_utc - ts.astimezone(timezone.utc)).total_seconds(), 0.0)
    return max((agora_local - ts).total_seconds(), 0.0)


def _avaliar_status_host(
    id_host: int,
    ws_snapshot: dict,
    db_last_seen: datetime | None,
    agora_utc: datetime,
    agora_local: datetime,
) -> tuple[str, bool, datetime | None, int | None]:
    ws_meta = ws_snapshot.get(id_host)
    ws_conectado = ws_meta is not None
    last_seen = ws_meta["last_seen"] if ws_meta and ws_meta.get("last_seen") else db_last_seen
    diff = _segundos_desde(last_seen, agora_utc, agora_local)

    if ws_conectado or (diff is not None and diff < 30):
        return "online", ws_conectado, last_seen, 0
    if diff is not None and diff < 120:
        return "warning", False, last_seen, int(diff)
    if diff is not None:
        return "offline", False, last_seen, int(diff)
    return "sem_dados", False, None, None


def _filtrar_metricas_validas(metricas: list[str] | None) -> list[str]:
    if not metricas:
        return list(TODAS_METRICAS)
    validas = [m for m in metricas if m in TODAS_METRICAS]
    return validas or list(TODAS_METRICAS)


async def _obter_ultimas_por_host_map(db: AsyncSession) -> tuple[dict[int, dict[str, float]], dict[int, datetime]]:
    ultimas = await crud_metricas.get_ultimas_metricas_todos_hosts(db)
    valores: dict[int, dict[str, float]] = {}
    timestamps: dict[int, datetime] = {}
    for m in ultimas:
        chave = m.tipo_metrica.value if hasattr(m.tipo_metrica, "value") else str(m.tipo_metrica)
        valores.setdefault(m.id_host, {})[chave] = float(m.valor)
        prev = timestamps.get(m.id_host)
        if m.data_coleta and (prev is None or m.data_coleta > prev):
            timestamps[m.id_host] = m.data_coleta
    return valores, timestamps


# =====================================================================
# 1. RELATÓRIO DE INFRAESTRUTURA
# =====================================================================
@router.get("/infraestrutura", response_model=schemas.RelatorioInfraResponse)
async def relatorio_infraestrutura(
    periodo: Literal["1h", "6h", "24h", "7d", "30d", "custom"] = Query("24h"),
    desde: datetime | None = Query(None),
    ate: datetime | None = Query(None),
    id_setor: int | None = Query(None),
    id_org: int | None = Query(None),
    metricas: list[str] | None = Query(None),
    somente_offline: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    periodo_label, inicio, fim = _resolver_periodo(periodo, desde, ate)
    metricas_sel = _filtrar_metricas_validas(metricas)
    agora_utc = datetime.now(timezone.utc)
    agora_local = datetime.now()
    org_scope = resolve_org_scope(current_user, id_org)

    setores = await crud_setores.get_setores(db, id_org=org_scope, limit=1000)
    setores_map = {s.id_setor: s.nome for s in setores}
    hosts = await crud_hosts.get_hosts(db, id_setor=id_setor, id_org=org_scope, limit=1000)
    host_ids = [h.id_host for h in hosts]

    ws_snapshot = manager.get_active_snapshot()
    ultimas_vals, ultimas_ts = await _obter_ultimas_por_host_map(db)

    # Agregação de métricas no período selecionado
    stats_por_host: dict[int, dict[str, schemas.MetricaEstatistica]] = {}
    if host_ids:
        enums_sel = [TipoMetricaEnum(m) for m in metricas_sel]
        stmt_stats = (
            select(
                Metrica.id_host,
                Metrica.tipo_metrica,
                func.avg(Metrica.valor).label("media"),
                func.max(Metrica.valor).label("maximo"),
                func.min(Metrica.valor).label("minimo"),
                func.count(Metrica.id_metrica).label("amostras"),
            )
            .where(
                Metrica.id_host.in_(host_ids),
                Metrica.tipo_metrica.in_(enums_sel),
                Metrica.data_coleta >= inicio,
                Metrica.data_coleta <= fim,
            )
            .group_by(Metrica.id_host, Metrica.tipo_metrica)
        )
        rows = (await db.execute(stmt_stats)).all()
        for id_h, tipo_m, media, maximo, minimo, amostras in rows:
            chave = tipo_m.value if hasattr(tipo_m, "value") else str(tipo_m)
            ultimo = ultimas_vals.get(id_h, {}).get(chave, float(media or 0.0))
            stats_por_host.setdefault(id_h, {})[chave] = schemas.MetricaEstatistica(
                media=round(float(media or 0.0), 2),
                maximo=round(float(maximo or 0.0), 2),
                minimo=round(float(minimo or 0.0), 2),
                ultimo=round(float(ultimo), 2),
                amostras=int(amostras or 0),
            )

    # Alertas no período
    alertas_lista = await crud_alertas.listar_alertas_detalhados(
        db,
        id_user=current_user.id_user,
        id_setor=id_setor,
        id_org=org_scope,
        desde=inicio,
        ate=fim,
        limit=200,
    )
    alertas_por_host: dict[int, dict[str, int]] = {}
    for a in alertas_lista:
        bucket = alertas_por_host.setdefault(a["id_host"], {"total": 0, "criticos": 0, "avisos": 0})
        bucket["total"] += 1
        if a["nivel"] == AlertaNivelEnum.critico:
            bucket["criticos"] += 1
        elif a["nivel"] == AlertaNivelEnum.aviso:
            bucket["avisos"] += 1

    hosts_itens: list[schemas.RelatorioInfraHostItem] = []
    hosts_online = hosts_warning = hosts_offline = 0
    acumulador_medias: dict[str, list[float]] = {m: [] for m in metricas_sel}
    picos_globais: dict[str, float] = {m: 0.0 for m in metricas_sel}

    for h in hosts:
        status_h, ws_on, last_seen, _ = _avaliar_status_host(
            h.id_host, ws_snapshot, ultimas_ts.get(h.id_host), agora_utc, agora_local
        )
        if status_h == "online":
            hosts_online += 1
        elif status_h == "warning":
            hosts_warning += 1
        else:
            hosts_offline += 1

        if somente_offline and status_h == "online":
            continue

        h_stats = stats_por_host.get(h.id_host, {})
        metricas_item: dict[str, schemas.MetricaEstatistica] = {}
        for m_key in metricas_sel:
            st = h_stats.get(m_key)
            if st is None:
                u = ultimas_vals.get(h.id_host, {}).get(m_key, 0.0)
                st = schemas.MetricaEstatistica(
                    media=0.0, maximo=0.0, minimo=0.0, ultimo=round(float(u), 2), amostras=0
                )
            else:
                acumulador_medias[m_key].append(st.media)
                if st.maximo > picos_globais[m_key]:
                    picos_globais[m_key] = st.maximo
            metricas_item[m_key] = st

        a_counts = alertas_por_host.get(h.id_host, {"total": 0, "criticos": 0, "avisos": 0})
        hosts_itens.append(
            schemas.RelatorioInfraHostItem(
                id_host=h.id_host,
                nome=h.nome,
                ip=str(h.ip),
                mac_address=h.mac_address,
                sistema_operacional=h.sistema_operacional,
                id_setor=h.id_setor,
                setor_nome=setores_map.get(h.id_setor) if h.id_setor else None,
                status=status_h,
                ws_conectado=ws_on,
                ultima_coleta=last_seen,
                cpu_nucleos=h.cpu_nucleos,
                ram_total_gb=h.ram_total_gb,
                armazenamento_total_gb=h.armazenamento_total_gb,
                metricas=metricas_item,
                alertas_total=a_counts["total"],
                alertas_criticos=a_counts["criticos"],
                alertas_avisos=a_counts["avisos"],
            )
        )

    medias_globais = {
        m: round(sum(vals) / len(vals), 2) if vals else 0.0
        for m, vals in acumulador_medias.items()
    }

    resumo = schemas.RelatorioInfraResumo(
        periodo=periodo_label,
        desde=inicio,
        ate=fim,
        total_hosts=len(hosts),
        hosts_online=hosts_online,
        hosts_warning=hosts_warning,
        hosts_offline=hosts_offline,
        total_alertas=len(alertas_lista),
        alertas_criticos=sum(1 for a in alertas_lista if a["nivel"] == AlertaNivelEnum.critico),
        alertas_avisos=sum(1 for a in alertas_lista if a["nivel"] == AlertaNivelEnum.aviso),
        medias_globais=medias_globais,
        picos_globais={m: round(v, 2) for m, v in picos_globais.items()},
    )

    return schemas.RelatorioInfraResponse(
        resumo=resumo,
        metricas_filtradas=metricas_sel,
        hosts=hosts_itens,
        alertas=[schemas.AlertaDetalhadoResponse(**a) for a in alertas_lista[:50]],
    )


# =====================================================================
# 2. RELATÓRIO DE ANÁLISE DE REDE
# =====================================================================
@router.get("/rede", response_model=schemas.RelatorioRedeResponse)
async def relatorio_rede(
    periodo: Literal["1h", "6h", "24h", "7d", "30d", "custom"] = Query("24h"),
    desde: datetime | None = Query(None),
    ate: datetime | None = Query(None),
    id_setor: int | None = Query(None),
    id_org: int | None = Query(None),
    gap_segundos: int = Query(60, ge=15, le=3600),
    somente_offline: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    periodo_label, inicio, fim = _resolver_periodo(periodo, desde, ate)
    agora_utc = datetime.now(timezone.utc)
    agora_local = datetime.now()
    org_scope = resolve_org_scope(current_user, id_org)

    setores = await crud_setores.get_setores(db, id_org=org_scope, limit=1000)
    setores_map = {s.id_setor: s.nome for s in setores}
    hosts = await crud_hosts.get_hosts(db, id_setor=id_setor, id_org=org_scope, limit=1000)
    hosts_map = {h.id_host: h for h in hosts}
    host_ids = list(hosts_map.keys())

    ws_snapshot = manager.get_active_snapshot()
    _, ultimas_ts = await _obter_ultimas_por_host_map(db)

    # Estatísticas de download / upload por host
    net_stats: dict[int, dict[str, tuple[float, float]]] = {}
    if host_ids:
        stmt_net = (
            select(
                Metrica.id_host,
                Metrica.tipo_metrica,
                func.avg(Metrica.valor).label("media"),
                func.max(Metrica.valor).label("maximo"),
            )
            .where(
                Metrica.id_host.in_(host_ids),
                Metrica.tipo_metrica.in_([TipoMetricaEnum.rede_download, TipoMetricaEnum.rede_upload]),
                Metrica.data_coleta >= inicio,
                Metrica.data_coleta <= fim,
            )
            .group_by(Metrica.id_host, Metrica.tipo_metrica)
        )
        for id_h, tipo_m, media, maximo in (await db.execute(stmt_net)).all():
            chave = tipo_m.value if hasattr(tipo_m, "value") else str(tipo_m)
            net_stats.setdefault(id_h, {})[chave] = (float(media or 0.0), float(maximo or 0.0))

    # Detecção de quedas de rede (lacunas > gap_segundos entre coletas consecutivas de um host)
    quedas: list[schemas.QuedaRedeItem] = []
    quedas_por_host: dict[int, int] = {}

    if host_ids:
        sql_quedas = text(
            """
            WITH batimentos AS (
                SELECT DISTINCT
                    id_host,
                    date_trunc('second', data_coleta) AS ts
                FROM metricas
                WHERE id_host = ANY(:host_ids)
                  AND data_coleta >= :inicio
                  AND data_coleta <= :fim
            ),
            diffs AS (
                SELECT
                    id_host,
                    LAG(ts) OVER (PARTITION BY id_host ORDER BY ts) AS inicio_queda,
                    ts AS fim_queda,
                    EXTRACT(EPOCH FROM (ts - LAG(ts) OVER (PARTITION BY id_host ORDER BY ts))) AS duracao
                FROM batimentos
            )
            SELECT id_host, inicio_queda, fim_queda, duracao
            FROM diffs
            WHERE duracao >= :gap_segundos
            ORDER BY fim_queda DESC
            LIMIT 200
            """
        )
        rows_q = (
            await db.execute(
                sql_quedas,
                {
                    "host_ids": host_ids,
                    "inicio": inicio,
                    "fim": fim,
                    "gap_segundos": gap_segundos,
                },
            )
        ).all()
        for id_h, ini_q, fim_q, dur in rows_q:
            h = hosts_map.get(id_h)
            if not h:
                continue
            quedas_por_host[id_h] = quedas_por_host.get(id_h, 0) + 1
            quedas.append(
                schemas.QuedaRedeItem(
                    id_host=id_h,
                    host_nome=h.nome,
                    host_ip=str(h.ip),
                    setor_nome=setores_map.get(h.id_setor) if h.id_setor else None,
                    inicio=ini_q,
                    fim=fim_q,
                    duracao_segundos=int(dur),
                )
            )

    hosts_rede: list[schemas.RelatorioRedeHostItem] = []
    dispositivos_offline: list[schemas.RelatorioRedeHostItem] = []
    down_medias: list[float] = []
    up_medias: list[float] = []
    down_pico_global = 0.0
    up_pico_global = 0.0

    for h in hosts:
        status_h, ws_on, last_seen, tempo_off = _avaliar_status_host(
            h.id_host, ws_snapshot, ultimas_ts.get(h.id_host), agora_utc, agora_local
        )
        h_net = net_stats.get(h.id_host, {})
        d_med, d_max = h_net.get("rede_download", (0.0, 0.0))
        u_med, u_max = h_net.get("rede_upload", (0.0, 0.0))

        if d_med > 0:
            down_medias.append(d_med)
        if u_med > 0:
            up_medias.append(u_med)
        down_pico_global = max(down_pico_global, d_max)
        up_pico_global = max(up_pico_global, u_max)

        item = schemas.RelatorioRedeHostItem(
            id_host=h.id_host,
            nome=h.nome,
            ip=str(h.ip),
            setor_nome=setores_map.get(h.id_setor) if h.id_setor else None,
            status=status_h,
            ws_conectado=ws_on,
            ultima_coleta=last_seen,
            tempo_offline_segundos=tempo_off if status_h != "online" else 0,
            download_media_kbps=round(d_med, 2),
            download_max_kbps=round(d_max, 2),
            upload_media_kbps=round(u_med, 2),
            upload_max_kbps=round(u_max, 2),
            quedas_detectadas=quedas_por_host.get(h.id_host, 0),
        )
        if status_h != "online":
            dispositivos_offline.append(item)
        if not somente_offline or status_h != "online":
            hosts_rede.append(item)

    stmt_dom = select(func.count(DominioBloqueado.id_dominio)).where(DominioBloqueado.ativo.is_(True))
    if org_scope is not None:
        stmt_dom = stmt_dom.where(DominioBloqueado.id_org == org_scope)
    dom_ativos = (await db.execute(stmt_dom)).scalar() or 0

    resumo = schemas.RelatorioRedeResumo(
        periodo=periodo_label,
        desde=inicio,
        ate=fim,
        total_hosts=len(hosts),
        dispositivos_offline=len(dispositivos_offline),
        total_quedas_rede=len(quedas),
        download_media_kbps=round(sum(down_medias) / len(down_medias), 2) if down_medias else 0.0,
        download_pico_kbps=round(down_pico_global, 2),
        upload_media_kbps=round(sum(up_medias) / len(up_medias), 2) if up_medias else 0.0,
        upload_pico_kbps=round(up_pico_global, 2),
        dominios_bloqueados_ativos=int(dom_ativos),
    )

    return schemas.RelatorioRedeResponse(
        resumo=resumo,
        hosts=hosts_rede,
        quedas=quedas,
        dispositivos_offline=dispositivos_offline,
    )


# =====================================================================
# 3. RELATÓRIO DE SETORES
# =====================================================================
@router.get("/setores", response_model=schemas.RelatorioSetoresResponse)
async def relatorio_setores(
    periodo: Literal["1h", "6h", "24h", "7d", "30d", "custom"] = Query("24h"),
    desde: datetime | None = Query(None),
    ate: datetime | None = Query(None),
    id_setor: int | None = Query(None),
    id_org: int | None = Query(None),
    metricas: list[str] | None = Query(None),
    ordenar_por: Literal["incidentes", "offline", "hosts", "nome"] = Query("incidentes"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    periodo_label, inicio, fim = _resolver_periodo(periodo, desde, ate)
    metricas_sel = _filtrar_metricas_validas(metricas)
    agora_utc = datetime.now(timezone.utc)
    agora_local = datetime.now()
    org_scope = resolve_org_scope(current_user, id_org)

    todos_setores = await crud_setores.get_setores(db, id_org=org_scope, limit=1000)
    if id_setor is not None:
        todos_setores = [s for s in todos_setores if s.id_setor == id_setor]

    hosts = await crud_hosts.get_hosts(db, id_setor=id_setor, id_org=org_scope, limit=1000)
    ws_snapshot = manager.get_active_snapshot()
    _, ultimas_ts = await _obter_ultimas_por_host_map(db)

    # Telemetria agregada por setor no período
    enums_sel = [TipoMetricaEnum(m) for m in metricas_sel]
    stmt_tel = (
        select(
            Host.id_setor,
            Metrica.tipo_metrica,
            func.avg(Metrica.valor).label("media"),
            func.max(Metrica.valor).label("maximo"),
            func.min(Metrica.valor).label("minimo"),
            func.count(Metrica.id_metrica).label("amostras"),
        )
        .join(Host, Host.id_host == Metrica.id_host)
        .where(
            Metrica.tipo_metrica.in_(enums_sel),
            Metrica.data_coleta >= inicio,
            Metrica.data_coleta <= fim,
        )
        .group_by(Host.id_setor, Metrica.tipo_metrica)
    )
    if id_setor is not None:
        stmt_tel = stmt_tel.where(Host.id_setor == id_setor)
    if org_scope is not None:
        stmt_tel = stmt_tel.where(Host.id_org == org_scope)

    tel_por_setor: dict[int | None, dict[str, schemas.MetricaEstatistica]] = {}
    for sid, tipo_m, media, maximo, minimo, amostras in (await db.execute(stmt_tel)).all():
        chave = tipo_m.value if hasattr(tipo_m, "value") else str(tipo_m)
        tel_por_setor.setdefault(sid, {})[chave] = schemas.MetricaEstatistica(
            media=round(float(media or 0.0), 2),
            maximo=round(float(maximo or 0.0), 2),
            minimo=round(float(minimo or 0.0), 2),
            ultimo=round(float(media or 0.0), 2),
            amostras=int(amostras or 0),
        )

    # Alertas no período agrupados por setor
    alertas_periodo = await crud_alertas.listar_alertas_detalhados(
        db,
        id_user=current_user.id_user,
        id_setor=id_setor,
        id_org=org_scope,
        desde=inicio,
        ate=fim,
        limit=500,
    )
    alertas_por_setor: dict[int | None, dict[str, int]] = {}
    for a in alertas_periodo:
        sid = a["id_setor"]
        b = alertas_por_setor.setdefault(
            sid, {"total": 0, "ativos": 0, "criticos": 0, "avisos": 0}
        )
        b["total"] += 1
        if a["status"] == AlertaStatusEnum.ativo:
            b["ativos"] += 1
        if a["nivel"] == AlertaNivelEnum.critico:
            b["criticos"] += 1
        elif a["nivel"] == AlertaNivelEnum.aviso:
            b["avisos"] += 1

    # Agrupar hosts por setor
    hosts_por_setor: dict[int | None, list[Host]] = {}
    for h in hosts:
        hosts_por_setor.setdefault(h.id_setor, []).append(h)

    def _montar_item(
        sid: int | None,
        nome: str,
        descricao: str | None,
        cidr_block: str | None,
        capacidade: int | None,
        ativo: bool,
    ) -> schemas.RelatorioSetorItem:
        grupo = hosts_por_setor.get(sid, [])
        online = warning = offline = 0
        for h in grupo:
            st, _, _, _ = _avaliar_status_host(
                h.id_host, ws_snapshot, ultimas_ts.get(h.id_host), agora_utc, agora_local
            )
            if st == "online":
                online += 1
            elif st == "warning":
                warning += 1
            else:
                offline += 1

        al = alertas_por_setor.get(sid, {"total": 0, "ativos": 0, "criticos": 0, "avisos": 0})
        total_h = len(grupo)
        taxa = round(al["total"] / total_h, 2) if total_h > 0 else float(al["total"])

        tel_dict = {}
        raw_tel = tel_por_setor.get(sid, {})
        for m_key in metricas_sel:
            tel_dict[m_key] = raw_tel.get(m_key, schemas.MetricaEstatistica())

        return schemas.RelatorioSetorItem(
            id_setor=sid,
            nome=nome,
            descricao=descricao,
            cidr_block=cidr_block,
            capacidade_hosts=capacidade,
            ativo=ativo,
            total_hosts=total_h,
            hosts_online=online,
            hosts_warning=warning,
            hosts_offline=offline,
            total_alertas=al["total"],
            alertas_ativos=al["ativos"],
            alertas_criticos=al["criticos"],
            alertas_avisos=al["avisos"],
            taxa_incidentes_por_host=taxa,
            telemetria=tel_dict,
        )

    itens_setores: list[schemas.RelatorioSetorItem] = [
        _montar_item(
            s.id_setor, s.nome, s.descricao, s.cidr_block, s.capacidade_hosts, s.ativo
        )
        for s in todos_setores
    ]

    if id_setor is None and hosts_por_setor.get(None):
        itens_setores.append(
            _montar_item(
                None,
                "Sem Setor",
                "Hosts ainda não atribuídos a um setor",
                None,
                None,
                True,
            )
        )

    if ordenar_por == "incidentes":
        itens_setores.sort(key=lambda x: (-x.total_alertas, -x.taxa_incidentes_por_host, x.nome))
    elif ordenar_por == "offline":
        itens_setores.sort(key=lambda x: (-x.hosts_offline, -x.total_alertas, x.nome))
    elif ordenar_por == "hosts":
        itens_setores.sort(key=lambda x: (-x.total_hosts, x.nome))
    else:
        itens_setores.sort(key=lambda x: x.nome.lower())

    mais_inc = max(itens_setores, key=lambda x: x.total_alertas, default=None)
    mais_off = max(itens_setores, key=lambda x: x.hosts_offline, default=None)

    resumo = schemas.RelatorioSetoresResumo(
        periodo=periodo_label,
        desde=inicio,
        ate=fim,
        total_setores=len(itens_setores),
        total_hosts=sum(x.total_hosts for x in itens_setores),
        total_offline=sum(x.hosts_offline for x in itens_setores),
        total_incidentes=sum(x.total_alertas for x in itens_setores),
        setor_mais_incidentes=mais_inc.nome if mais_inc and mais_inc.total_alertas > 0 else None,
        setor_mais_offline=mais_off.nome if mais_off and mais_off.hosts_offline > 0 else None,
    )

    return schemas.RelatorioSetoresResponse(
        resumo=resumo,
        metricas_filtradas=metricas_sel,
        setores=itens_setores,
    )
