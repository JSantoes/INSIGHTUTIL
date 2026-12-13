"""
InsightUtil — Motor Automático de Avaliação de Alertas

Avalia cada MetricaBatch recebida dos agentes e cria, escala ou resolve
automaticamente registros na tabela `alertas` sem duplicar alertas ativos.
"""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AlertaNivelEnum, AlertaStatusEnum, TipoMetricaEnum
from app.models.models import Alerta

# Limiares padrão: (aviso, critico, resolucao_histerese, rotulo)
REGRAS_METRICAS: dict[TipoMetricaEnum, tuple[float, float, float, str]] = {
    TipoMetricaEnum.cpu_uso: (80.0, 90.0, 70.0, "Uso de CPU"),
    TipoMetricaEnum.ram_uso: (85.0, 95.0, 75.0, "Uso de memória RAM"),
    TipoMetricaEnum.disco_uso: (85.0, 95.0, 80.0, "Uso de disco"),
}


def obter_limiares() -> dict[str, float]:
    cpu = REGRAS_METRICAS[TipoMetricaEnum.cpu_uso]
    ram = REGRAS_METRICAS[TipoMetricaEnum.ram_uso]
    disco = REGRAS_METRICAS[TipoMetricaEnum.disco_uso]
    return {
        "cpu_threshold": cpu[0],
        "cpu_critico": cpu[1],
        "memory_threshold": ram[0],
        "memory_critico": ram[1],
        "disk_threshold": disco[0],
        "disk_critico": disco[1],
    }


def atualizar_limiares(
    cpu_threshold: float | None = None,
    memory_threshold: float | None = None,
    disk_threshold: float | None = None,
) -> dict[str, float]:
    if cpu_threshold is not None:
        aviso = round(max(1.0, min(98.0, float(cpu_threshold))), 1)
        critico = round(min(99.0, max(aviso + 5.0, aviso + 10.0)), 1)
        resolve = round(max(1.0, aviso - 10.0), 1)
        REGRAS_METRICAS[TipoMetricaEnum.cpu_uso] = (aviso, critico, resolve, "Uso de CPU")

    if memory_threshold is not None:
        aviso = round(max(1.0, min(98.0, float(memory_threshold))), 1)
        critico = round(min(99.0, max(aviso + 5.0, aviso + 10.0)), 1)
        resolve = round(max(1.0, aviso - 10.0), 1)
        REGRAS_METRICAS[TipoMetricaEnum.ram_uso] = (aviso, critico, resolve, "Uso de memória RAM")

    if disk_threshold is not None:
        aviso = round(max(1.0, min(98.0, float(disk_threshold))), 1)
        critico = round(min(99.0, max(aviso + 5.0, aviso + 10.0)), 1)
        resolve = round(max(1.0, aviso - 5.0), 1)
        REGRAS_METRICAS[TipoMetricaEnum.disco_uso] = (aviso, critico, resolve, "Uso de disco")

    return obter_limiares()


async def avaliar_metricas_e_gerar_alertas(
    db: AsyncSession,
    id_host: int,
    metricas: list,
) -> None:
    """
    Avalia o lote de métricas de um host e sincroniza alertas ativos no banco.
    """
    agora = datetime.now()
    alterou = False

    for item in metricas:
        tipo = getattr(item, "tipo_metrica", None)
        valor = getattr(item, "valor", None)
        if tipo not in REGRAS_METRICAS or valor is None:
            continue

        lim_aviso, lim_critico, lim_resolve, rotulo = REGRAS_METRICAS[tipo]
        valor_num = float(valor)

        stmt = (
            select(Alerta)
            .where(
                Alerta.id_host == id_host,
                Alerta.tipo_metrica == tipo,
                Alerta.status == AlertaStatusEnum.ativo,
            )
            .order_by(Alerta.criado_em.desc())
            .limit(1)
        )
        alerta_ativo = (await db.execute(stmt)).scalar_one_or_none()

        if valor_num >= lim_critico:
            descricao = f"{rotulo} crítico em {valor_num:.1f}% (limite {lim_critico:.0f}%)."
            if alerta_ativo is None:
                db.add(
                    Alerta(
                        id_host=id_host,
                        tipo_metrica=tipo,
                        nivel=AlertaNivelEnum.critico,
                        descricao=descricao,
                        valor_disparo=round(valor_num, 2),
                        status=AlertaStatusEnum.ativo,
                    )
                )
                alterou = True
            elif alerta_ativo.nivel != AlertaNivelEnum.critico:
                alerta_ativo.nivel = AlertaNivelEnum.critico
                alerta_ativo.descricao = descricao
                alerta_ativo.valor_disparo = round(valor_num, 2)
                db.add(alerta_ativo)
                alterou = True

        elif valor_num >= lim_aviso:
            descricao = f"{rotulo} elevado em {valor_num:.1f}% (limite {lim_aviso:.0f}%)."
            if alerta_ativo is None:
                db.add(
                    Alerta(
                        id_host=id_host,
                        tipo_metrica=tipo,
                        nivel=AlertaNivelEnum.aviso,
                        descricao=descricao,
                        valor_disparo=round(valor_num, 2),
                        status=AlertaStatusEnum.ativo,
                    )
                )
                alterou = True

        elif valor_num < lim_resolve and alerta_ativo is not None:
            alerta_ativo.status = AlertaStatusEnum.resolvido
            alerta_ativo.resolvido_em = agora
            db.add(alerta_ativo)
            alterou = True

    if alterou:
        await db.commit()
