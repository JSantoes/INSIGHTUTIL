from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AuditLog, Usuario


async def registrar_auditoria(
    db: AsyncSession,
    acao: str,
    id_org: int | None = None,
    id_user: int | None = None,
    recurso: str | None = None,
    detalhes: str | None = None,
    ip_origem: str | None = None,
) -> AuditLog:
    log = AuditLog(
        id_org=id_org,
        id_user=id_user,
        acao=acao[:80],
        recurso=(recurso or "")[:120] or None,
        detalhes=(detalhes or "")[:500] or None,
        ip_origem=(ip_origem or "")[:64] or None,
    )
    db.add(log)
    await db.flush()
    return log


async def contar_auditoria(
    db: AsyncSession,
    id_org: int | None = None,
    id_user: int | None = None,
) -> int:
    stmt = select(func.count(AuditLog.id_log))
    if id_org is not None:
        stmt = stmt.where(AuditLog.id_org == id_org)
    if id_user is not None:
        stmt = stmt.where(AuditLog.id_user == id_user)
    return int((await db.execute(stmt)).scalar() or 0)


async def listar_auditoria(
    db: AsyncSession,
    id_org: int | None = None,
    id_user: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict]:
    stmt = (
        select(AuditLog, Usuario.nome.label("user_nome"), Usuario.email.label("user_email"))
        .outerjoin(Usuario, Usuario.id_user == AuditLog.id_user)
    )
    if id_org is not None:
        stmt = stmt.where(AuditLog.id_org == id_org)
    if id_user is not None:
        stmt = stmt.where(AuditLog.id_user == id_user)
    stmt = stmt.order_by(desc(AuditLog.criado_em), desc(AuditLog.id_log)).offset(max(offset, 0)).limit(limit)

    rows = (await db.execute(stmt)).all()
    return [
        {
            "id_log": log.id_log,
            "id_org": log.id_org,
            "id_user": log.id_user,
            "usuario_nome": user_nome,
            "usuario_email": user_email,
            "acao": log.acao,
            "recurso": log.recurso,
            "detalhes": log.detalhes,
            "ip_origem": log.ip_origem,
            "criado_em": log.criado_em,
        }
        for log, user_nome, user_email in rows
    ]
