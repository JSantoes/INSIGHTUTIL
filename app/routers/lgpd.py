"""
InsightUtil — Conformidade LGPD (Lei nº 13.709/2018) e Marco Civil da Internet

Implementa os direitos do titular previstos no Art. 18 da LGPD:
- Transparência, Política de Privacidade e Termos de Uso (/politica)
- Registro de consentimento explícito (/consentimento)
- Acesso e Portabilidade de dados pessoais em JSON (/meus-dados)
- Consulta à trilha de auditoria (/auditoria)
- Eliminação / Anonimização de conta (/minha-conta)
"""

import hashlib
import os
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.security_middleware import get_client_ip
from app.core.tenant import resolve_org_scope
from app.crud import auditoria as crud_auditoria
from app.crud import organizacoes as crud_orgs
from app.models.models import Host, RefreshToken, Usuario
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/lgpd", tags=["LGPD & Privacidade"])

VERSAO_TERMOS_ATUAL = "1.0"


class ConsentimentoRequest(BaseModel):
    aceito: bool
    versao_termos: str = VERSAO_TERMOS_ATUAL


@router.get("/politica")
async def obter_politica_lgpd():
    """Política de Privacidade, Termos de Uso e inventário de tratamento (público)."""
    retencao_metricas_dias = int(os.getenv("METRICS_RETENTION_DAYS", "90"))
    retencao_auditoria_dias = int(os.getenv("AUDIT_RETENTION_DAYS", "180"))
    dpo_email = os.getenv("LGPD_DPO_EMAIL", "privacidade@insightutil.local")

    return {
        "versao_termos": VERSAO_TERMOS_ATUAL,
        "legislacao_aplicavel": [
            "LGPD — Lei nº 13.709/2018 (Proteção de Dados Pessoais)",
            "Marco Civil da Internet — Lei nº 12.965/2014 (Guarda de registros de acesso)",
            "OWASP Top 10 (Boas práticas de segurança em aplicações web)",
        ],
        "controlador": "Responsável pela instância InsightUtil",
        "encarregado_dpo": dpo_email,
        "bases_legais": [
            "Consentimento do titular (Art. 7º, I da LGPD) para criação de conta e gestão de perfil.",
            "Execução de contrato / prestação de serviço de monitoramento (Art. 7º, V).",
            "Legítimo interesse e segurança da informação / prevenção a incidentes (Art. 7º, IX).",
            "Cumprimento de obrigação legal para registros de auditoria (Art. 7º, II e Marco Civil).",
        ],
        "dados_coletados": {
            "dados_cadastrais": [
                "Nome completo, e-mail e papel de acesso (armazenamento de senha exclusivamente com hash bcrypt).",
                "Data/hora e versão do aceite de consentimento LGPD.",
            ],
            "dados_tecnicos_telemetria": [
                "Hostname, endereço IP de rede, endereço MAC, especificações de hardware (CPU/RAM/Disco/SO).",
                "Métricas numéricas agregadas: % CPU, % RAM, % Disco, contagem de processos e taxa de rede (kbps).",
            ],
            "dados_nao_coletados": [
                "NÃO captura teclas digitadas (keylogger), capturas de tela, arquivos pessoais, histórico de navegação ou senhas.",
            ],
        },
        "retencao": {
            "metricas_telemetria_dias": retencao_metricas_dias,
            "logs_auditoria_dias": retencao_auditoria_dias,
            "observacao": (
                "Logs de acesso e auditoria são mantidos pelo prazo mínimo legal de 6 meses "
                "(Art. 15 do Marco Civil da Internet)."
            ),
        },
        "direitos_titular_art18": [
            "Confirmação da existência de tratamento e acesso aos dados (GET /api/v1/lgpd/meus-dados).",
            "Portabilidade dos dados em formato estruturado JSON.",
            "Correção de dados incompletos, inexatos ou desatualizados.",
            "Revogação do consentimento e eliminação/anonimização da conta (DELETE /api/v1/lgpd/minha-conta).",
            "Revogação imediata de todas as sessões ativas (POST /auth/logout-all).",
        ],
    }


@router.post("/consentimento")
async def registrar_consentimento(
    dados: ConsentimentoRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    current_user.consentimento_lgpd = bool(dados.aceito)
    current_user.consentimento_lgpd_em = datetime.now() if dados.aceito else None
    current_user.versao_termos = dados.versao_termos
    db.add(current_user)
    await db.flush()

    await crud_auditoria.registrar_auditoria(
        db,
        acao="lgpd.consentimento_atualizado",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso=f"usuario:{current_user.id_user}",
        detalhes=f"Consentimento LGPD={dados.aceito} (versão {dados.versao_termos}).",
        ip_origem=get_client_ip(request),
    )

    return {
        "consentimento_lgpd": current_user.consentimento_lgpd,
        "consentimento_lgpd_em": current_user.consentimento_lgpd_em,
        "versao_termos": current_user.versao_termos,
    }


@router.get("/meus-dados")
async def exportar_meus_dados(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Art. 18, II e V da LGPD — Exportação completa dos dados pessoais do titular em JSON."""
    org = (
        await crud_orgs.get_organizacao_by_id(db, current_user.id_org)
        if current_user.id_org is not None
        else None
    )

    hosts_stmt = select(Host).where(Host.id_org == current_user.id_org) if current_user.id_org else select(Host).where(Host.owner_user_id == current_user.id_user)
    hosts = (await db.execute(hosts_stmt)).scalars().all()
    meus_logs = await crud_auditoria.listar_auditoria(db, id_user=current_user.id_user, limit=200)

    await crud_auditoria.registrar_auditoria(
        db,
        acao="lgpd.exportacao_dados",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso=f"usuario:{current_user.id_user}",
        detalhes="Titular solicitou exportação de dados pessoais (Art. 18 LGPD).",
        ip_origem=get_client_ip(request),
    )

    return {
        "gerado_em": datetime.now().isoformat(),
        "fundamento_legal": "Art. 18, incisos II e V da Lei nº 13.709/2018 (LGPD)",
        "titular": {
            "id_user": current_user.id_user,
            "nome": current_user.nome,
            "email": current_user.email,
            "papel": current_user.papel,
            "ativo": current_user.ativo,
            "criado_em": current_user.criado_em.isoformat() if current_user.criado_em else None,
            "consentimento_lgpd": current_user.consentimento_lgpd,
            "consentimento_lgpd_em": current_user.consentimento_lgpd_em.isoformat() if current_user.consentimento_lgpd_em else None,
            "versao_termos": current_user.versao_termos,
        },
        "organizacao": {
            "id_org": org.id_org,
            "nome": org.nome,
            "slug": org.slug,
        } if org else None,
        "hosts_sob_tutela": [
            {
                "id_host": h.id_host,
                "nome": h.nome,
                "ip": str(h.ip),
                "mac_address": h.mac_address,
                "sistema_operacional": h.sistema_operacional,
            }
            for h in hosts
        ],
        "logs_auditoria_proprios": [
            {
                "acao": l["acao"],
                "recurso": l["recurso"],
                "detalhes": l["detalhes"],
                "ip_origem": l["ip_origem"],
                "criado_em": l["criado_em"].isoformat() if l["criado_em"] else None,
            }
            for l in meus_logs
        ],
    }


@router.get("/auditoria")
async def listar_logs_auditoria_org(
    limit: int = Query(100, ge=1, le=300),
    page: int | None = Query(None, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    is_admin_or_oracle = current_user.papel in ("admin", "oraculo")
    org_scope = resolve_org_scope(current_user) if is_admin_or_oracle else None
    user_scope = None if is_admin_or_oracle else current_user.id_user

    if page is not None:
        total = await crud_auditoria.contar_auditoria(db, id_org=org_scope, id_user=user_scope)
        total_pages = max((total + page_size - 1) // page_size, 1)
        safe_page = min(page, total_pages)
        offset = (safe_page - 1) * page_size
        items = await crud_auditoria.listar_auditoria(
            db, id_org=org_scope, id_user=user_scope, limit=page_size, offset=offset
        )
        return {
            "items": items,
            "total": total,
            "page": safe_page,
            "page_size": page_size,
            "total_pages": total_pages,
        }

    return await crud_auditoria.listar_auditoria(db, id_org=org_scope, id_user=user_scope, limit=limit)


@router.delete("/minha-conta")
async def anonimizar_minha_conta(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Art. 18, VI da LGPD — Eliminação/Anonimização irreversível dos dados pessoais do titular.
    Revoga todos os tokens ativos e preserva apenas o registro técnico anônimo para obrigação legal.
    """
    if current_user.papel == "oraculo":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A conta Oráculo não pode ser auto-anonimizada enquanto o modo Oráculo estiver ativo.",
        )

    agora = datetime.now()
    anon_hash = hashlib.sha256(f"{current_user.id_user}:{agora.isoformat()}".encode()).hexdigest()[:12]

    await crud_auditoria.registrar_auditoria(
        db,
        acao="lgpd.anonimizacao_conta",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso=f"usuario:{current_user.id_user}",
        detalhes="Titular exerceu direito de eliminação/anonimização (Art. 18, VI LGPD).",
        ip_origem=get_client_ip(request),
    )

    current_user.nome = f"Usuário Anonimizado #{current_user.id_user}"
    current_user.email = f"anon-{current_user.id_user}-{anon_hash}@anonimizado.local"
    current_user.ativo = False
    current_user.consentimento_lgpd = False
    current_user.anonimizado_em = agora
    db.add(current_user)

    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.id_user == current_user.id_user)
        .values(revogado=True)
    )
    await db.flush()

    return {
        "status": "anonimizado",
        "mensagem": "Seus dados pessoais foram anonimizados e todas as sessões foram revogadas conforme a LGPD.",
    }
