from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.core.dependencies import (
    BootstrapContext,
    get_current_user,
    require_bootstrap_key,
    require_bootstrap_or_agent_key,
    require_papel,
)
from app.core.tenant import assert_same_org, resolve_org_scope
from app.crud import agent_keys as crud_agent_keys
from app.crud import auditoria as crud_auditoria
from app.crud import hosts as crud_hosts
from app.crud import metricas as crud_metricas
from app.crud import organizacoes as crud_orgs
from app.crud import setores as crud_setores
from app.models.models import AgentKey, Usuario
from app.services.database import get_db
from app.services.network_cidr import encontrar_setor_por_ip
from app.services.websocket_manager import manager

router = APIRouter(prefix="/api/v1/hosts", tags=["Hosts"])


def _segundos_desde(
    ts: datetime | None,
    agora_utc: datetime,
    agora_local: datetime,
) -> float | None:
    if ts is None:
        return None
    if ts.tzinfo is not None:
        return max((agora_utc - ts.astimezone(timezone.utc)).total_seconds(), 0.0)
    return max((agora_local - ts).total_seconds(), 0.0)

@router.get("/", response_model=list[schemas.HostResponse])
async def listar_hosts(
    ativo: bool | None = Query(None),
    id_setor: int | None = Query(None),
    id_org: int | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    org_scope = resolve_org_scope(current_user, id_org)
    return await crud_hosts.get_hosts(db, ativo, id_setor, id_org=org_scope, skip=skip, limit=limit)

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
    assert_same_org(current_user, host.id_org, "Host")

    if dados.id_setor is not None:
        from app.crud.setores import get_setor_by_id
        setor = await get_setor_by_id(db, dados.id_setor)
        if not setor:
            raise HTTPException(status_code=404, detail="Setor não encontrado")
        assert_same_org(current_user, setor.id_org, "Setor")
        if not setor.ativo:
            raise HTTPException(status_code=422, detail="Não é possível associar host a um setor inativo")

    return await crud_hosts.atribuir_setor(db, host, dados.id_setor)

@router.get("/topologia", response_model=schemas.TopologiaResponse)
async def obter_topologia(
    id_org: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Retorna a topologia completa em tempo real (Core -> Setores -> Hosts)
    combinando o estado ativo em memória do WebSocketManager com os dados
    persistidos no PostgreSQL/TimescaleDB (isolado por organização).
    """
    agora_utc = datetime.now(timezone.utc)
    agora_local = datetime.now()
    org_scope = resolve_org_scope(current_user, id_org)

    hosts = await crud_hosts.get_hosts(db, id_org=org_scope, skip=0, limit=1000)
    setores_ativos = await crud_setores.get_setores(db, ativo=True, id_org=org_scope, skip=0, limit=1000)
    ws_snapshot = manager.get_active_snapshot()

    # Últimas métricas persistidas por host (fallback e histórico para offline)
    ultimas_db = await crud_metricas.get_ultimas_metricas_todos_hosts(db)
    db_metricas_por_host: dict[int, dict[str, float]] = {}
    db_last_seen_por_host: dict[int, datetime] = {}

    for m in ultimas_db:
        chave = m.tipo_metrica.value if hasattr(m.tipo_metrica, "value") else str(m.tipo_metrica)
        db_metricas_por_host.setdefault(m.id_host, {})[chave] = float(m.valor)
        atual_ts = db_last_seen_por_host.get(m.id_host)
        if m.data_coleta and (atual_ts is None or m.data_coleta > atual_ts):
            db_last_seen_por_host[m.id_host] = m.data_coleta

    setores_ativos_map = {s.id_setor: s for s in setores_ativos}

    # Agrupamento de hosts por nó de setor
    hosts_por_setor_node: dict[str, list[schemas.TopologiaNode]] = {
        f"setor-{s.id_setor}": [] for s in setores_ativos
    }
    hosts_sem_setor: list[schemas.TopologiaNode] = []

    host_nodes: list[schemas.TopologiaNode] = []
    host_edges: list[schemas.TopologiaEdge] = []

    hosts_online = 0
    hosts_warning = 0
    hosts_offline = 0
    hosts_sem_dados = 0
    enlaces_ativos = 0
    trafego_download_total = 0.0
    trafego_upload_total = 0.0
    cargas_ativas: list[float] = []

    for host in hosts:
        ws_meta = ws_snapshot.get(host.id_host)
        ws_conectado = ws_meta is not None

        # Mescla métricas do banco com o snapshot instantâneo do WebSocket
        valores = dict(db_metricas_por_host.get(host.id_host, {}))
        if ws_meta and ws_meta.get("ultimo_batch"):
            valores.update(ws_meta["ultimo_batch"])

        last_seen: datetime | None = (
            ws_meta["last_seen"]
            if ws_meta and ws_meta.get("last_seen")
            else db_last_seen_por_host.get(host.id_host)
        )
        connected_at: datetime | None = ws_meta.get("connected_at") if ws_meta else None

        status_host, enlace_ativo = manager.resolve_host_status(
            host.id_host,
            last_seen=last_seen,
            agora_utc=agora_utc,
            agora_local=agora_local,
        )

        if status_host == "online":
            hosts_online += 1
        elif status_host == "warning":
            hosts_warning += 1
        elif status_host == "offline":
            hosts_offline += 1
        else:
            hosts_sem_dados += 1

        if enlace_ativo:
            enlaces_ativos += 1

        tem_metricas = len(valores) > 0
        cpu_val = round(float(valores.get("cpu_uso", 0.0)), 1)
        ram_val = round(float(valores.get("ram_uso", 0.0)), 1)
        disco_val = round(float(valores.get("disco_uso", 0.0)), 1)
        proc_val = round(float(valores.get("processos_total", 0.0)), 1)
        down_val = round(float(valores.get("rede_download", 0.0)), 2) if enlace_ativo else 0.0
        up_val = round(float(valores.get("rede_upload", 0.0)), 2) if enlace_ativo else 0.0

        carga_principal = round(max(cpu_val, ram_val), 1) if tem_metricas else None
        if enlace_ativo and carga_principal is not None:
            cargas_ativas.append(carga_principal)
            trafego_download_total += down_val
            trafego_upload_total += up_val

        metricas_obj = schemas.TopologiaMetricas(
            cpu_uso=cpu_val,
            ram_uso=ram_val,
            disco_uso=disco_val,
            processos_total=proc_val,
            rede_download=round(float(valores.get("rede_download", 0.0)), 2),
            rede_upload=round(float(valores.get("rede_upload", 0.0)), 2),
        )

        host_node_id = f"host-{host.id_host}"
        host_node = schemas.TopologiaNode(
            id=host_node_id,
            tipo="host",
            label=host.nome,
            status=status_host,
            carga_principal=carga_principal if enlace_ativo or status_host == "warning" else None,
            id_setor=host.id_setor if host.id_setor in setores_ativos_map else None,
            id_host=host.id_host,
            nome=host.nome,
            ip=str(host.ip),
            mac_address=host.mac_address,
            sistema_operacional=host.sistema_operacional,
            cpu_modelo=host.cpu_modelo,
            cpu_nucleos=host.cpu_nucleos,
            ram_total_gb=host.ram_total_gb,
            armazenamento_total_gb=host.armazenamento_total_gb,
            gpu_modelo=host.gpu_modelo,
            ativo=host.ativo,
            ws_conectado=ws_conectado,
            connected_at=connected_at,
            last_seen=last_seen,
            metricas=metricas_obj,
        )
        host_nodes.append(host_node)

        if host.id_setor is not None and host.id_setor in setores_ativos_map:
            setor_node_id = f"setor-{host.id_setor}"
            hosts_por_setor_node[setor_node_id].append(host_node)
        else:
            setor_node_id = "setor-sem"
            hosts_sem_setor.append(host_node)

        host_edges.append(
            schemas.TopologiaEdge(
                id=f"edge-{setor_node_id}-{host_node_id}",
                source=setor_node_id,
                target=host_node_id,
                tipo="setor_host",
                ativo=enlace_ativo,
                status=status_host,
                carga=host_node.carga_principal,
                download_kbps=down_val,
                upload_kbps=up_val,
            )
        )

    # Monta nós e enlaces de Setores (CORE -> SETOR)
    setor_nodes: list[schemas.TopologiaNode] = []
    setor_edges: list[schemas.TopologiaEdge] = []

    def _build_setor_node_and_edge(
        node_id: str,
        label: str,
        id_setor: int | None,
        descricao: str | None,
        ativo: bool,
        grupo_hosts: list[schemas.TopologiaNode],
    ):
        total_h = len(grupo_hosts)
        online_h = sum(1 for h in grupo_hosts if h.status == "online")
        warning_h = sum(1 for h in grupo_hosts if h.status == "warning")

        down_setor = round(
            sum(h.metricas.rede_download for h in grupo_hosts if h.status == "online" and h.metricas),
            2,
        )
        up_setor = round(
            sum(h.metricas.rede_upload for h in grupo_hosts if h.status == "online" and h.metricas),
            2,
        )
        cargas_setor = [
            h.carga_principal
            for h in grupo_hosts
            if h.status == "online" and h.carga_principal is not None
        ]
        carga_media = round(sum(cargas_setor) / len(cargas_setor), 1) if cargas_setor else None

        if online_h > 0:
            status_setor = "online"
        elif warning_h > 0:
            status_setor = "warning"
        elif total_h > 0:
            status_setor = "offline"
        else:
            status_setor = "sem_dados"

        setor_nodes.append(
            schemas.TopologiaNode(
                id=node_id,
                tipo="setor",
                label=label,
                status=status_setor,
                carga_principal=carga_media,
                id_setor=id_setor,
                descricao=descricao,
                ativo=ativo,
                total_hosts=total_h,
                hosts_online=online_h,
            )
        )
        setor_edges.append(
            schemas.TopologiaEdge(
                id=f"edge-core-{node_id}",
                source="core",
                target=node_id,
                tipo="core_setor",
                ativo=online_h > 0,
                status=status_setor,
                carga=carga_media,
                download_kbps=down_setor,
                upload_kbps=up_setor,
            )
        )

    for setor in setores_ativos:
        node_id = f"setor-{setor.id_setor}"
        _build_setor_node_and_edge(
            node_id=node_id,
            label=setor.nome,
            id_setor=setor.id_setor,
            descricao=setor.descricao,
            ativo=setor.ativo,
            grupo_hosts=hosts_por_setor_node.get(node_id, []),
        )

    if hosts_sem_setor:
        _build_setor_node_and_edge(
            node_id="setor-sem",
            label="Sem Setor",
            id_setor=None,
            descricao="Hosts cadastrados ainda não vinculados a um setor",
            ativo=True,
            grupo_hosts=hosts_sem_setor,
        )

    carga_core = round(sum(cargas_ativas) / len(cargas_ativas), 1) if cargas_ativas else 0.0
    core_node = schemas.TopologiaNode(
        id="core",
        tipo="core",
        label="INSIGHTUTIL-CORE",
        status="online",
        carga_principal=carga_core,
        total_hosts=len(hosts),
        hosts_online=hosts_online,
    )

    resumo = schemas.TopologiaResumo(
        total_setores_ativos=len(setores_ativos),
        total_hosts=len(hosts),
        enlaces_ativos=enlaces_ativos,
        hosts_online=hosts_online,
        hosts_warning=hosts_warning,
        hosts_offline=hosts_offline,
        hosts_sem_dados=hosts_sem_dados,
        trafego_download_total_kbps=round(trafego_download_total, 2),
        trafego_upload_total_kbps=round(trafego_upload_total, 2),
        atualizado_em=agora_utc,
    )

    return schemas.TopologiaResponse(
        resumo=resumo,
        nodes=[core_node, *setor_nodes, *host_nodes],
        edges=[*setor_edges, *host_edges],
    )


@router.get("/validar-mac")
async def validar_mac(
    mac_address: str,
    db: AsyncSession = Depends(get_db),
    auth_cred: AgentKey | BootstrapContext = Depends(require_bootstrap_or_agent_key),
):
    host = await crud_hosts.get_host_by_mac(db, mac_address)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    if isinstance(auth_cred, AgentKey) and auth_cred.id_host != host.id_host:
        raise HTTPException(status_code=401, detail="X-Agent-Key não pertence a este host")
    if isinstance(auth_cred, BootstrapContext) and auth_cred.id_org is not None:
        # Quando o usuário autentica o agente com a chave exclusiva da sua organização
        # (ou quando o host ainda está sem organização), vincula/transfere o host para
        # a organização autenticada. O perfil Oráculo continua enxergando todas as orgs.
        precisa_transferir = (not auth_cred.is_global and host.id_org != auth_cred.id_org) or (host.id_org is None)
        if precisa_transferir:
            org_anterior = host.id_org
            host.id_org = auth_cred.id_org
            setores_org = await crud_setores.get_setores(db, ativo=True, id_org=auth_cred.id_org, limit=1000)
            host.id_setor = encontrar_setor_por_ip(str(host.ip), setores_org)
            db.add(host)
            await crud_agent_keys.revogar_agent_keys_host(db, host.id_host)
            org_destino = await crud_orgs.get_organizacao_by_id(db, auth_cred.id_org)
            if org_destino:
                org_destino.ultima_atividade = datetime.now()
                db.add(org_destino)
            await crud_auditoria.registrar_auditoria(
                db,
                acao="host.vinculado_organizacao",
                id_org=auth_cred.id_org,
                recurso=f"host:{host.id_host}",
                detalhes=f"Host '{host.nome}' ({host.mac_address}) vinculado à organização #{auth_cred.id_org} (anterior: {org_anterior}).",
            )
            await db.flush()
    org_atual = (
        await crud_orgs.get_organizacao_by_id(db, host.id_org)
        if host.id_org is not None
        else None
    )
    return {
        "id_host": host.id_host,
        "id_org": host.id_org,
        "organizacao_nome": org_atual.nome if org_atual else None,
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
    assert_same_org(current_user, host.id_org, "Host")
    return host

@router.post("/registrar")
async def registrar_host(
    host_data: schemas.HostCreate,
    db: AsyncSession = Depends(get_db),
    bootstrap_ctx: BootstrapContext = Depends(require_bootstrap_key),
):
    try:
        id_org_alvo = bootstrap_ctx.id_org
        setores_ativos = await crud_setores.get_setores(db, ativo=True, id_org=id_org_alvo, limit=1000)
        id_setor_auto = encontrar_setor_por_ip(host_data.ip, setores_ativos)

        if id_org_alvo is not None:
            org = await crud_orgs.get_organizacao_by_id(db, id_org_alvo)
            if org:
                org.ultima_atividade = datetime.now()
                db.add(org)

        host_existente = await crud_hosts.get_host_by_mac(db, host_data.mac_address)
        if host_existente:
            mudou_org = (
                id_org_alvo is not None
                and ((not bootstrap_ctx.is_global and host_existente.id_org != id_org_alvo) or host_existente.id_org is None)
            )
            if mudou_org:
                org_anterior = host_existente.id_org
                host_existente.id_org = id_org_alvo
                host_existente.id_setor = id_setor_auto
                await crud_agent_keys.revogar_agent_keys_host(db, host_existente.id_host)
                await crud_auditoria.registrar_auditoria(
                    db,
                    acao="host.vinculado_organizacao",
                    id_org=id_org_alvo,
                    recurso=f"host:{host_existente.id_host}",
                    detalhes=f"Host '{host_existente.nome}' ({host_existente.mac_address}) vinculado à organização #{id_org_alvo} (anterior: {org_anterior}).",
                )
            elif host_existente.id_setor is None and id_setor_auto is not None:
                host_existente.id_setor = id_setor_auto

            host_existente.nome = host_data.nome
            host_existente.ip = host_data.ip
            host_existente.sistema_operacional = host_data.sistema_operacional
            db.add(host_existente)
            await db.flush()
            return {
                "mensagem": "Host já conhecido",
                "id_host": host_existente.id_host,
                "id_setor": host_existente.id_setor,
                "id_org": host_existente.id_org,
                "organizacao_nome": bootstrap_ctx.org_nome,
            }

        novo_host = await crud_hosts.create_host(
            db,
            host_data,
            id_setor=id_setor_auto,
            id_org=id_org_alvo,
        )
        return {
            "mensagem": "Host registado com sucesso",
            "id_host": novo_host.id_host,
            "id_setor": novo_host.id_setor,
            "id_org": novo_host.id_org,
            "organizacao_nome": bootstrap_ctx.org_nome,
        }

    except HTTPException:
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Erro interno ao registrar host.")

@router.post("/", response_model=schemas.HostResponse)
async def criar_host(
    host: schemas.HostCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin")),
):
    try:
        setores_ativos = await crud_setores.get_setores(db, ativo=True, id_org=current_user.id_org, limit=1000)
        id_setor_auto = encontrar_setor_por_ip(host.ip, setores_ativos)

        host_existente = await crud_hosts.get_host_by_mac(db, host.mac_address)
        if host_existente:
            assert_same_org(current_user, host_existente.id_org, "Host")
            return host_existente

        return await crud_hosts.create_host(
            db,
            host,
            id_setor=id_setor_auto,
            id_org=current_user.id_org,
            owner_user_id=current_user.id_user,
        )

    except HTTPException:
        raise
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Erro interno ao criar host.")

