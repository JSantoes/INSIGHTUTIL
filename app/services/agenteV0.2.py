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
import os, psutil, uuid
from getmac import get_mac_address

# Configuração de Logs para vermos o show acontecendo no terminal
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# ==========================================
# CONFIGURAÇÕES BASE
# ==========================================
URL_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api/v1")

# Truque Sênior: Garante que o arquivo seja salvo EXATAMENTE na mesma pasta deste script
DIRETORIO_ATUAL = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_CONFIG = os.path.join(DIRETORIO_ATUAL, "agente_config.json")

INTERVALO_SEGUNDOS = 5

def obter_ip_local():
    """Descobre o IP local da máquina na rede."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

def obter_mac_address():
    """Obtém MAC address real da placa de rede (imutável)"""
    mac = get_mac_address()
    if not mac:
        # Fallback: gera UUID persistente baseado em hardware
        mac = str(uuid.getnode())
    return mac.upper()

def auto_registrar():
    """Auto-descoberta baseada em MAC address"""
    mac_real = obter_mac_address()
    
    # ====== TENTA LER JSON (CACHE LOCAL) ======
    if os.path.exists(ARQUIVO_CONFIG):
        try:
            with open(ARQUIVO_CONFIG, "r") as f:
                config = json.load(f)
                logger.info(f"JSON encontrado. ID: {config['id_host']}")
                return config['id_host']  # ← Rápido, sem query
        except Exception as e:
            logger.warning(f"JSON corrompido ou ilegível: {e}")
            # Continua... vai validar pelo MAC
    
    # ====== SE JSON NÃO EXISTE OU ESTÁ CORROMPIDO ======
    # Consulta o banco usando MAC como chave
    try:
        resp = requests.post(
            f"{URL_BASE}/hosts/validar-mac",
            json={"mac_address": mac_real},
            timeout=5
        )
        
        if resp.status_code == 200:
            host_data = resp.json()
            id_host = host_data["id_host"]
            
            # Reescreve o JSON para cache futuro
            with open(ARQUIVO_CONFIG, "w") as f:
                json.dump({
                    "id_host": id_host,
                    "mac_address": mac_real,
                    "recuperado_em": datetime.now().isoformat()
                }, f)
            
            logger.info(f"✓ Host recuperado do banco! ID: {id_host}")
            return id_host
        
        elif resp.status_code == 404:
            # MAC não existe no banco → host novo
            logger.info("MAC não encontrado. Registrando como novo host...")
            return registrar_novo_host(mac_real)
    
    except Exception as e:
        logger.error(f"Erro ao validar MAC: {e}")
        # Tenta registrar como novo (fallback)
        return registrar_novo_host(mac_real)