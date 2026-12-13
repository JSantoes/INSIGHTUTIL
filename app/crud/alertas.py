from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AlertaNivelEnum, AlertaStatusEnum
from app.models.models import Alerta, AlertaUsuario, Host, Setor


async def listar_alertas_detalhados(
    db: AsyncSession,
    id_user: int,
    status: AlertaStatusEnum | None = None,
    nivel: AlertaNivelEnum | None = None,
    id_host: int | None = None,
    id_setor: int | None = None,
    id_org: int | None = None,
    desde: datetime | None = None,
    ate: datetime | None = None,
    limit: int = 100,
) -> list[dict]:
    stmt = (
        select(
            Alerta,
            Host.nome.label("host_nome"),
            Host.ip.label("host_ip"),
            Host.id_setor.label("id_setor"),
            Setor.nome.label("setor_nome"),
            AlertaUsuario.status.label("leitura_status"),
        )
        .join(Host, Host.id_host == Alerta.id_host)
        .outerjoin(Setor, Setor.id_setor == Host.id_setor)
        .outerjoin(
            AlertaUsuario,
            (AlertaUsuario.id_alerta == Alerta.id_alerta) & (AlertaUsuario.id_user == id_user),
        )
    )

    if status is not None:
        stmt = stmt.where(Alerta.status == status)
    if nivel is not None:
        stmt = stmt.where(Alerta.nivel == nivel)
    if id_host is not None:
        stmt = stmt.where(Alerta.id_host == id_host)
    if id_setor is not None:
        stmt = stmt.where(Host.id_setor == id_setor)
    if id_org is not None:
        stmt = stmt.where(Host.id_org == id_org)
    if desde is not None:
        stmt = stmt.where(Alerta.criado_em >= desde)
    if ate is not None:
        stmt = stmt.where(Alerta.criado_em <= ate)

    stmt = stmt.order_by(desc(Alerta.criado_em)).limit(limit)
    rows = (await db.execute(stmt)).all()

    itens: list[dict] = []
    for alerta, host_nome, host_ip, h_setor, setor_nome, leitura_status in rows:
        itens.append(
            {
                "id_alerta": alerta.id_alerta,
                "id_host": alerta.id_host,
                "host_nome": host_nome,
                "host_ip": str(host_ip),
                "id_setor": h_setor,
                "setor_nome": setor_nome,
                "tipo_metrica": alerta.tipo_metrica,
                "nivel": alerta.nivel,
                "descricao": alerta.descricao,
                "valor_disparo": alerta.valor_disparo,
                "status": alerta.status,
                "criado_em": alerta.criado_em,
                "resolvido_em": alerta.resolvido_em,
                "lido": leitura_status == "lido",
            }
        )
    return itens


async def get_alerta_by_id(db: AsyncSession, id_alerta: int) -> Alerta | None:
    stmt = select(Alerta).where(Alerta.id_alerta == id_alerta)
    return (await db.execute(stmt)).scalar_one_or_none()


async def atualizar_status_alerta(
    db: AsyncSession,
    alerta: Alerta,
    novo_status: AlertaStatusEnum,
) -> Alerta:
    alerta.status = novo_status
    if novo_status == AlertaStatusEnum.resolvido:
        alerta.resolvido_em = datetime.now()
    elif novo_status == AlertaStatusEnum.ativo:
        alerta.resolvido_em = None
    db.add(alerta)
    await db.flush()
    await db.refresh(alerta)
    return alerta


async def marcar_alerta_lido(db: AsyncSession, id_user: int, id_alerta: int) -> None:
    stmt = select(AlertaUsuario).where(
        AlertaUsuario.id_user == id_user,
        AlertaUsuario.id_alerta == id_alerta,
    )
    existente = (await db.execute(stmt)).scalar_one_or_none()
    if existente:
        existente.status = "lido"
        existente.data_visualizacao = datetime.now()
        db.add(existente)
    else:
        db.add(
            AlertaUsuario(
                id_user=id_user,
                id_alerta=id_alerta,
                status="lido",
                data_visualizacao=datetime.now(),
            )
        )
    await db.flush()


async def marcar_todos_ativos_lidos(
    db: AsyncSession,
    id_user: int,
    id_org: int | None = None,
) -> int:
    stmt = (
        select(Alerta.id_alerta)
        .join(Host, Host.id_host == Alerta.id_host)
        .where(Alerta.status == AlertaStatusEnum.ativo)
    )
    if id_org is not None:
        stmt = stmt.where(Host.id_org == id_org)
    ids = (await db.execute(stmt)).scalars().all()
    for id_alerta in ids:
        await marcar_alerta_lido(db, id_user, id_alerta)
    return len(ids)
