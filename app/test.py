#!/usr/bin/env python3
"""
=============================================================================
  TESTE ISOLADO: Validação de Coleta de MAC Address
=============================================================================

Execute: python test_mac_validation.py

Este script testa APENAS a função de obtenção de MAC, sem dependências
do agente completo.
"""

import psutil
import logging

# ==========================================
# CONFIGURAÇÃO DE LOGS
# ==========================================
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ==========================================
# FUNÇÃO DE COLETA E VALIDAÇÃO DE MAC
# ==========================================

def obter_mac_ativo_filtrado():
    """
    Obtém MAC address de interface de rede FÍSICA e com TRÁFEGO REAL
    
    Filtros aplicados:
    1. Interfaces com tráfego real (bytes_sent > 0 e bytes_recv > 0)
    2. Exclui VMs/emuladas (virtualbox, vmware, docker, etc)
    3. Exclui loopback (validação por IP 127.x.x.x)
    4. Retorna a primeira válida
    
    Returns:
        tuple: (nome_interface, mac_address) ou (None, None) se não encontrar
    """
    stats = psutil.net_if_stats()
    io_counters = psutil.net_io_counters(pernic=True)
    if_addrs = psutil.net_if_addrs()
    
    # Termos comuns em nomes de interfaces virtuais para ignorar
    termos_ignorar = [
        'virtualbox', 'vbox', 'vmware', 'vmnet',  # VMs
        'loopback', 'lo',                          # Loopback
        'veth', 'docker', 'br-',                   # Docker
        'virbr', 'qemu', 'vnet',                   # KVM
        'tap', 'tun', 'teredo'                     # Tunnels
    ]

    for interface, addrs in if_addrs.items():
        nome_minusculo = interface.lower()
        
        # 1. Filtra pelo nome da interface (exclui VMs e virtuais)
        if any(termo in nome_minusculo for termo in termos_ignorar):
            logger.debug(f"Ignorando interface virtual/emulada: {interface}")
            continue
            
        # 2. Verifica se a interface está UP e tem tráfego real
        if interface in stats and stats[interface].isup:
            if interface in io_counters:
                io = io_counters[interface]
                
                # Deve ter trafegado dados (bytes_sent > 0 e bytes_recv > 0)
                if io.bytes_sent > 0 and io.bytes_recv > 0:
                    # 3. Busca o MAC, garantindo que não é loopback
                    mac = None
                    is_loopback_ip = False
                    
                    for addr in addrs:
                        # AF_LINK é o address family para MAC addresses
                        if addr.family == psutil.AF_LINK:
                            mac = addr.address
                        # Validação extra: rejeita se tiver IP loopback (127.x.x.x)
                        elif addr.address.startswith("127."):
                            is_loopback_ip = True
                    
                    if mac and not is_loopback_ip:
                        logger.info(f"✓ MAC encontrado: Interface={interface}, MAC={mac}")
                        return interface, mac
    
    logger.warning("⚠️ Nenhuma interface física com tráfego ativo encontrada")
    return None, None


# ==========================================
# TESTES DETALHADOS
# ==========================================

def listar_todas_interfaces():
    """Lista TODAS as interfaces para debug"""
    logger.info("\n" + "="*70)
    logger.info("📋 TODAS AS INTERFACES DO SISTEMA")
    logger.info("="*70 + "\n")
    
    stats = psutil.net_if_stats()
    io_counters = psutil.net_io_counters(pernic=True)
    if_addrs = psutil.net_if_addrs()
    
    termos_ignorar = [
        'virtualbox', 'vbox', 'vmware', 'vmnet',
        'loopback', 'lo',
        'veth', 'docker', 'br-',
        'virbr', 'qemu', 'vnet',
        'tap', 'tun', 'teredo'
    ]
    
    print(f"{'Interface':<15} {'Status':<8} {'Tipo':<12} {'Bytes Sent':<12} {'Bytes Recv':<12} {'MAC':<20}")
    print("-" * 90)
    
    for interface, addrs in if_addrs.items():
        nome_minusculo = interface.lower()
        
        # Determina tipo
        is_virtual = any(termo in nome_minusculo for termo in termos_ignorar)
        tipo = "❌ VIRTUAL" if is_virtual else "✅ FÍSICA"
        
        # Status
        status = stats[interface].isup if interface in stats else False
        status_str = "🟢 UP" if status else "🔴 DOWN"
        
        # Tráfego
        bytes_sent = "N/A"
        bytes_recv = "N/A"
        if interface in io_counters:
            bytes_sent = str(io_counters[interface].bytes_sent)
            bytes_recv = str(io_counters[interface].bytes_recv)
        
        # MAC
        mac = "N/A"
        for addr in addrs:
            if addr.family == psutil.AF_LINK:
                mac = addr.address
                break
        
        print(f"{interface:<15} {status_str:<8} {tipo:<12} {bytes_sent:<12} {bytes_recv:<12} {mac:<20}")
    
    print()


def testar_interface(interface):
    """Testa uma interface específica em detalhes"""
    logger.info(f"\n{'='*70}")
    logger.info(f"🔍 ANALISANDO INTERFACE: {interface}")
    logger.info(f"{'='*70}\n")
    
    stats = psutil.net_if_stats()
    io_counters = psutil.net_io_counters(pernic=True)
    if_addrs = psutil.net_if_addrs()
    
    # 1. Status
    if interface in stats:
        stat = stats[interface]
        logger.info(f"1️⃣  Status: {'UP ✓' if stat.isup else 'DOWN ✗'}")
        logger.info(f"   MTU: {stat.mtu}")
    else:
        logger.warning(f"1️⃣  Interface não encontrada em stats!")
        return
    
    # 2. Tráfego
    if interface in io_counters:
        io = io_counters[interface]
        logger.info(f"\n2️⃣  Tráfego:")
        logger.info(f"   Bytes enviados: {io.bytes_sent}")
        logger.info(f"   Bytes recebidos: {io.bytes_recv}")
        logger.info(f"   Tem tráfego? {'✓ SIM' if (io.bytes_sent > 0 and io.bytes_recv > 0) else '✗ NÃO'}")
    
    # 3. Endereços (IPv4, IPv6, MAC)
    if interface in if_addrs:
        logger.info(f"\n3️⃣  Endereços:")
        for addr in if_addrs[interface]:
            if addr.family == psutil.AF_LINK:
                logger.info(f"   MAC: {addr.address}")
            elif addr.family == socket.AF_INET:
                logger.info(f"   IPv4: {addr.address}")
            elif addr.family == socket.AF_INET6:
                logger.info(f"   IPv6: {addr.address}")
    
    # 4. Validação
    logger.info(f"\n4️⃣  Validação:")
    nome_minusculo = interface.lower()
    termos_ignorar = [
        'virtualbox', 'vbox', 'vmware', 'vmnet',
        'loopback', 'lo', 'veth', 'docker', 'br-',
        'virbr', 'qemu', 'vnet', 'tap', 'tun', 'teredo'
    ]
    
    is_virtual = any(termo in nome_minusculo for termo in termos_ignorar)
    logger.info(f"   Termo 'virtual' encontrado? {'SIM ❌' if is_virtual else 'NÃO ✓'}")
    
    is_loopback = False
    for addr in if_addrs.get(interface, []):
        if addr.address.startswith("127."):
            is_loopback = True
            break
    logger.info(f"   IP loopback (127.x)? {'SIM ❌' if is_loopback else 'NÃO ✓'}")
    
    print()


def main():
    """Executa os testes"""
    logger.info("\n" + "█" * 70)
    logger.info("  VALIDAÇÃO DE COLETA DE MAC ADDRESS")
    logger.info("█" * 70)
    
    # 1. Lista todas as interfaces
    listar_todas_interfaces()
    
    # 2. Testa as top 3 interfaces com mais tráfego
    logger.info(f"\n{'='*70}")
    logger.info("📊 ANALISANDO TOP 3 INTERFACES COM TRÁFEGO")
    logger.info(f"{'='*70}\n")
    
    io_counters = psutil.net_io_counters(pernic=True)
    interfaces_por_trafego = sorted(
        io_counters.items(),
        key=lambda x: x[1].bytes_sent + x[1].bytes_recv,
        reverse=True
    )
    
    for interface, _ in interfaces_por_trafego[:3]:
        testar_interface(interface)
    
    # 3. Chama a função real
    logger.info(f"\n{'='*70}")
    logger.info("🎯 EXECUTANDO: obter_mac_ativo_filtrado()")
    logger.info(f"{'='*70}\n")
    
    interface, mac = obter_mac_ativo_filtrado()
    
    # 4. Resultado final
    logger.info(f"\n{'='*70}")
    logger.info("✅ RESULTADO FINAL")
    logger.info(f"{'='*70}\n")
    
    if mac:
        logger.info(f"Interface: {interface}")
        logger.info(f"MAC Address: {mac}")
        logger.info(f"\n✓ Validação bem-sucedida!")
    else:
        logger.error(f"\n✗ Nenhuma interface válida encontrada")
        logger.error("   Possíveis causas:")
        logger.error("   - Nenhuma interface com tráfego real")
        logger.error("   - Apenas interfaces virtuais/loopback disponíveis")
        logger.error("   - Interface desligada")
    
    logger.info("\n" + "█" * 70 + "\n")


if __name__ == "__main__":
    import socket
    try:
        main()
    except Exception as e:
        logger.error(f"\n❌ ERRO: {e}", exc_info=True)