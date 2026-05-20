"""
InsightUtil — ENUMs

Fonte única de verdade para todos os tipos enumerados do projeto.
Os valores aqui devem ser IDÊNTICOS aos definidos no PostgreSQL.

Importado por:
- app/models/models.py  (SQLAlchemy: tipagem das colunas)
- app/models/schemas.py (Pydantic: validação de request/response)
"""

import enum


class TipoMetricaEnum(str, enum.Enum):
    cpu_uso         = "cpu_uso"
    ram_uso         = "ram_uso"
    disco_uso       = "disco_uso"
    rede_download   = "rede_download"
    rede_upload     = "rede_upload"
    processos_total = "processos_total"


class UnidadeEnum(str, enum.Enum):
    percentual  = "percentual"
    gb          = "gb"
    mb          = "mb"
    kbps        = "kbps"
    quantidade  = "quantidade"


class AlertaNivelEnum(str, enum.Enum):
    info    = "info"
    aviso   = "aviso"
    critico = "critico"


class AlertaStatusEnum(str, enum.Enum):
    ativo     = "ativo"
    resolvido = "resolvido"
    ignorado  = "ignorado"
