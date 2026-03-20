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

# Configuração de Logs para vermos o show acontecendo no terminal
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# ==========================================
# CONFIGURAÇÕES BASE
# ==========================================
URL_BASE = "http://127.0.0.1:8000/api/v1"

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

def auto_registrar():
    """Fase 1: Auto-Discovery e Registro do Host na API"""
    if os.path.exists(ARQUIVO_CONFIG):
        with open(ARQUIVO_CONFIG, "r") as f:
            config = json.load(f)
            logger.info(f"Crachá encontrado! Este host é o ID {config['id_host']}.")
            return config['id_host']

    logger.info("Primeira execução detectada. Coletando dados reais do hardware...")
    
    # Pega o nome comercial bonito da CPU
    info_cpu = cpuinfo.get_cpu_info()
    nome_comercial_cpu = info_cpu.get('brand_raw', platform.processor())

    dados_host = {
        "nome": platform.node(),
        "ip": obter_ip_local(),
        "sistema_operacional": f"{platform.system()} {platform.release()}",
        "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3)),
        "cpu_modelo": nome_comercial_cpu,
        "cpu_nucleos": psutil.cpu_count(logical=True),
        "armazenamento_total_gb": round(psutil.disk_usage('/').total / (1024 ** 3)),
        "gpu_modelo": "N/A"
    }

    logger.info(f"Registrando o Host '{dados_host['nome']}'...")

    try:
        resposta = requests.post(f"{URL_BASE}/hosts/registrar", json=dados_host, timeout=5)
        resposta.raise_for_status() 
        
        meu_novo_id = resposta.json()["id_host"]
        
        # Salva o arquivo na mesma pasta do script
        with open(ARQUIVO_CONFIG, "w") as f:
            json.dump({"id_host": meu_novo_id}, f)
            
        logger.info(f"Sucesso! Arquivo salvo em: {ARQUIVO_CONFIG}")
        logger.info(f"O meu ID oficial no banco é: {meu_novo_id}")
        return meu_novo_id

    except Exception as e:
        logger.error(f"Falha ao registrar na API. O servidor FastAPI está ligado? Erro: {str(e)}")
        sys.exit(1)

def coletar_e_enviar(id_host):
    """Fase 2: Loop de envio das métricas (O Coração do InsightUtil)"""
    logger.info(f"Iniciando envio de métricas (A cada {INTERVALO_SEGUNDOS}s)...")

    while True:
        try:
            # 1. Coleta os dados do sistema
            cpu_percentual = psutil.cpu_percent(interval=1)
            ram = psutil.virtual_memory()
            disco = psutil.disk_usage('/')
            total_processos = len(psutil.pids())

            # 2. Prepara o pacote (alinhado com os Enums do banco)
            metricas = [
                {"id_host": id_host, "tipo_metrica": "cpu_uso", "valor": cpu_percentual, "unidade": "percentual"},
                {"id_host": id_host, "tipo_metrica": "ram_uso", "valor": ram.percent, "unidade": "percentual"},
                {"id_host": id_host, "tipo_metrica": "disco_uso", "valor": disco.percent, "unidade": "percentual"},
                {"id_host": id_host, "tipo_metrica": "processos_total", "valor": total_processos, "unidade": "quantidade"},
            ]

            # 3. Dispara para a rota assíncrona (BackgroundTasks) da API
            for metrica in metricas:
                requests.post(f"{URL_BASE}/metricas/", json=metrica, timeout=3)
            
            logger.info(f"📡 [ID {id_host}] CPU: {cpu_percentual}% | RAM: {ram.percent}% | Processos: {total_processos}")

        except requests.exceptions.ConnectionError:
            logger.warning("⚠️ Falha de conexão: A API está offline. Tentando novamente...")
        except Exception as e:
            logger.error(f"❌ Erro crítico ao enviar métricas: {str(e)}")

        # Pausa antes de coletar de novo
        time.sleep(INTERVALO_SEGUNDOS)

if __name__ == "__main__":
    print("=== INICIANDO AGENTE INSIGHTUTIL ===")
    meu_id = auto_registrar()
    coletar_e_enviar(meu_id)