"""
InsightUtil — Serviço de Cálculo de Sub-redes / CIDR Block para Setores

Permite calcular automaticamente o bloco CIDR adequado a partir de um IP base
e da quantidade de dispositivos, normalizar blocos CIDR informados manualmente
e associar hosts a setores pela faixa de IP (Longest Prefix Match).
"""

import ipaddress
import math
from typing import Any


def _info_from_network(
    net: ipaddress.IPv4Network,
    capacidade_solicitada: int | None = None,
) -> dict[str, Any]:
    if net.prefixlen <= 30:
        primeiro_ip = str(ipaddress.IPv4Address(int(net.network_address) + 1))
        ultimo_ip = str(ipaddress.IPv4Address(int(net.broadcast_address) - 1))
        hosts_utilizaveis = max(net.num_addresses - 2, 0)
    else:
        primeiro_ip = str(net.network_address)
        ultimo_ip = str(net.broadcast_address)
        hosts_utilizaveis = net.num_addresses

    return {
        "cidr_block": str(net),
        "rede": str(net.network_address),
        "mascara": str(net.netmask),
        "prefixo": net.prefixlen,
        "primeiro_ip": primeiro_ip,
        "ultimo_ip": ultimo_ip,
        "broadcast": str(net.broadcast_address),
        "hosts_utilizaveis": hosts_utilizaveis,
        "capacidade_solicitada": capacidade_solicitada,
    }


def calcular_cidr_por_capacidade(ip_base: str, quantidade_dispositivos: int) -> dict[str, Any]:
    if quantidade_dispositivos < 1 or quantidade_dispositivos > 65534:
        raise ValueError("A quantidade de dispositivos deve estar entre 1 e 65534.")

    raw_ip = ip_base.strip().split("/")[0]
    try:
        ip_addr = ipaddress.IPv4Address(raw_ip)
    except ipaddress.AddressValueError as exc:
        raise ValueError(f"IP base inválido: '{ip_base}'. Use formato IPv4 (ex.: 192.168.10.0).") from exc

    # Soma 2 endereços reservados (rede + broadcast)
    enderecos_necessarios = quantidade_dispositivos + 2
    bits_host = max(2, math.ceil(math.log2(enderecos_necessarios)))
    prefixo = 32 - bits_host
    if prefixo < 8:
        raise ValueError("Faixa solicitada excede o limite máximo suportado (/8).")

    net = ipaddress.IPv4Network(f"{ip_addr}/{prefixo}", strict=False)
    return _info_from_network(net, capacidade_solicitada=quantidade_dispositivos)


def parse_cidr_block(cidr_str: str, capacidade_solicitada: int | None = None) -> dict[str, Any]:
    try:
        net = ipaddress.IPv4Network(cidr_str.strip(), strict=False)
    except ValueError as exc:
        raise ValueError(
            f"CIDR inválido: '{cidr_str}'. Use o formato IPv4/prefixo (ex.: 192.168.10.0/26)."
        ) from exc

    return _info_from_network(net, capacidade_solicitada=capacidade_solicitada)


def resolver_cidr_setor(
    cidr_block: str | None = None,
    ip_base: str | None = None,
    quantidade_dispositivos: int | None = None,
) -> tuple[str | None, int | None, dict[str, Any] | None]:
    """
    Resolve a faixa CIDR de um setor.
    Prioridade:
      1. Se ip_base e quantidade_dispositivos forem informados -> calcula o CIDR mínimo.
      2. Se cidr_block for informado -> valida e normaliza o CIDR.
      3. Se nenhum for informado -> setor sem faixa de IP (retorna None, None, None).
    """
    ip_limpo = (ip_base or "").strip()
    cidr_limpo = (cidr_block or "").strip()

    if ip_limpo and quantidade_dispositivos is not None:
        info = calcular_cidr_por_capacidade(ip_limpo, quantidade_dispositivos)
        return info["cidr_block"], quantidade_dispositivos, info

    if cidr_limpo:
        info = parse_cidr_block(cidr_limpo, capacidade_solicitada=quantidade_dispositivos)
        capacidade = quantidade_dispositivos or info["hosts_utilizaveis"]
        return info["cidr_block"], capacidade, info

    if ip_limpo and quantidade_dispositivos is None:
        if "/" in ip_limpo:
            info = parse_cidr_block(ip_limpo)
            return info["cidr_block"], info["hosts_utilizaveis"], info
        raise ValueError("Informe a quantidade de dispositivos ou um prefixo CIDR (ex.: /24).")

    return None, None, None


def ip_pertence_ao_cidr(ip_str: str, cidr_block: str | None) -> bool:
    if not cidr_block or not ip_str:
        return False
    try:
        ip_obj = ipaddress.ip_address(str(ip_str).split("/")[0].strip())
        net_obj = ipaddress.ip_network(cidr_block.strip(), strict=False)
        return ip_obj in net_obj
    except ValueError:
        return False


def encontrar_setor_por_ip(ip_str: str, setores: list[Any]) -> int | None:
    """
    Encontra o setor ativo cuja faixa CIDR contém o IP informado,
    priorizando a sub-rede mais específica (maior prefixlen — Longest Prefix Match).
    """
    if not ip_str:
        return None
    try:
        ip_obj = ipaddress.ip_address(str(ip_str).split("/")[0].strip())
    except ValueError:
        return None

    melhor_setor_id: int | None = None
    melhor_prefixo = -1

    for setor in setores:
        if not getattr(setor, "ativo", True) or not getattr(setor, "cidr_block", None):
            continue
        try:
            net = ipaddress.ip_network(setor.cidr_block.strip(), strict=False)
        except ValueError:
            continue
        if ip_obj in net and net.prefixlen > melhor_prefixo:
            melhor_prefixo = net.prefixlen
            melhor_setor_id = setor.id_setor

    return melhor_setor_id
