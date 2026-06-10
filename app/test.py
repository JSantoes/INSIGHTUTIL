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

def obter_mac_ativo_filtrado():
    stats = psutil.net_if_stats()
    io_counters = psutil.net_io_counters(pernic=True)
    if_addrs = psutil.net_if_addrs()
    
    # Termos comuns em nomes de interfaces virtuais para ignorar
    termos_ignorar = ['virtualbox', 'vbox', 'vmware', 'vmnet', 'loopback', 'lo', 'veth', 'docker', 'teredo']

    for interface, addrs in if_addrs.items():
        nome_minusculo = interface.lower()
        
        # 1. Filtra pelo nome da interface
        if any(termo in nome_minusculo for termo in termos_ignorar):
            continue
            
        # 2. Verifica se a interface está ligada e tem tráfego
        if interface in stats and stats[interface].isup:
            if interface in io_counters:
                io = io_counters[interface]
                
                if io.bytes_sent > 0 and io.bytes_recv > 0:
                    # 3. Busca o MAC, garantindo que não é IP de loopback
                    mac = None
                    is_loopback_ip = False
                    
                    for addr in addrs:
                        if addr.family == psutil.AF_LINK:
                            mac = addr.address
                        # Validação extra para checar se o IP não é local (127.0.0.1)
                        elif addr.address.startswith("127."):
                            is_loopback_ip = True
                    
                    if mac and not is_loopback_ip:
                        return interface, mac
    return None, None

interface, mac = obter_mac_ativo_filtrado()
if mac:
    print(f"Interface Física Ativa: {interface} | MAC: {mac}")
else:
    print("Nenhuma interface física com tráfego ativa encontrada.")
