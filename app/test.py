import os
import sys
import time
import json
import socket
import logging
import platform
import psutil 
import requests
import cpuinfo
from getmac import get_mac_address
# Configuração de Logs para vermos o show acontecendo no terminal

logger = logging.getLogger(__name__)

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
                        logger.info(f"MAC encontrado: Interface={interface}, MAC={mac}")
                        return interface, mac
    
    logger.warning("Nenhuma interface física com tráfego ativo encontrada")
    return None, None


# ============================================================
# TESTE
# ============================================================
if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
    
    print("\n" + "="*60)
    print("TESTE: Obtenção de MAC Address")
    print("="*60 + "\n")
    
    # Mostra todas as interfaces
    print("📋 TODAS AS INTERFACES:\n")
    stats = psutil.net_if_stats()
    for interface, stat in sorted(stats.items()):
        status = "🟢 UP" if stat.isup else "🔴 DOWN"
        virtual = "⚠️ VIRTUAL" if ob(interface) else "✓ FÍSICA"
        try:
            from getmac import get_mac_address
            mac = get_mac_address(interface=interface)
            print(f"  {status} | {interface:15} | {virtual:12} | MAC: {mac}")
        except:
            print(f"  {status} | {interface:15} | {virtual:12} | MAC: [erro]")
    
    print("\n" + "-"*60)
    print("🔍 MAC SELECIONADO:\n")
    
    mac_final = obter_mac_address()
    
    if mac_final:
        print(f"\n✅ MAC Address Final: {mac_final}\n")
    else:
        print("\n❌ Falha ao obter MAC Address\n")
    
    print("="*60 + "\n")