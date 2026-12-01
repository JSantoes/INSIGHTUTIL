#!/usr/bin/env python3
"""
=============================================================================
  AGENTE INSIGHTUTIL - COM VALIDAÇÃO DE MAC ADDRESS ATIVA
=============================================================================

Segurança:
  ✓ MAC address é a fonte da verdade (não pode ser spoofado facilmente)
  ✓ Valida apenas interfaces com tráfego real (bytes_sent > 0, bytes_recv > 0)
  ✓ Ignora interfaces virtuais (Docker, VirtualBox, VMware, KVM, etc)
  ✓ JSON é um cache opcional (não a fonte de identidade)
  ✓ Se JSON for apagado/corrompido, recupera automaticamente pelo MAC

=============================================================================
"""

import os
import sys
import time
import json
import socket
import logging
import platform
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv
import psutil
import requests
import websocket
import cpuinfo 

raiz_projeto = Path(__file__).resolve().parents[2]
load_dotenv(raiz_projeto / ".env")
load_dotenv()
# ==========================================
# CONFIGURAÇÃO DE LOGS
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==========================================
# CONFIGURAÇÕES BASE
# ==========================================
URL_BASE = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")
URL_RAIZ = URL_BASE.split("/api/v1", 1)[0]
BOOTSTRAP_KEY = os.getenv("AGENT_BOOTSTRAP_KEY", "")
DIRETORIO_ATUAL = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_CONFIG = os.path.join(DIRETORIO_ATUAL, "agente_config.json")
INTERVALO_SEGUNDOS = 2
INTERVALO_SYNC_DOMINIOS = 30
URL_WEBSOCKET = URL_BASE.replace("https://", "wss://", 1).replace("http://", "ws://", 1)
URL_WEBSOCKET = f"{URL_WEBSOCKET.split('/api/v1', 1)[0]}/ws/agente"
BACKOFF_MAXIMO_SEGUNDOS = 30
BLOCKLIST_START = "# >>> INSIGHTUTIL-BLOCKLIST-START >>>"
BLOCKLIST_END = "# <<< INSIGHTUTIL-BLOCKLIST-END <<<"


def _caminho_arquivo_hosts():
    if platform.system().lower() == "windows":
        return Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "drivers" / "etc" / "hosts"
    return Path("/etc/hosts")


def sincronizar_dominios_bloqueados(ultimo_conjunto=None):
    """
    Consulta domínios bloqueados ativos para este host e sincroniza um bloco
    gerenciado no arquivo hosts do SO (se o agente tiver permissão de escrita).
    """
    api_key = ler_api_key_cache()
    if not api_key:
        return ultimo_conjunto
    try:
        resp = requests.get(
            f"{URL_BASE}/dominios-bloqueados/agente/ativos",
            headers={"X-Agent-Key": api_key},
            timeout=5,
        )
        if resp.status_code != 200:
            return ultimo_conjunto
        dominios = sorted(set(resp.json().get("dominios") or []))
    except Exception:
        return ultimo_conjunto

    if ultimo_conjunto is not None and dominios == ultimo_conjunto:
        return dominios

    hosts_path = _caminho_arquivo_hosts()
    try:
        conteudo_atual = hosts_path.read_text(encoding="utf-8", errors="ignore")
        linhas_limpas = []
        dentro_bloco = False
        for linha in conteudo_atual.splitlines():
            if linha.strip() == BLOCKLIST_START:
                dentro_bloco = True
                continue
            if linha.strip() == BLOCKLIST_END:
                dentro_bloco = False
                continue
            if not dentro_bloco:
                linhas_limpas.append(linha)

        if dominios:
            bloco = [BLOCKLIST_START]
            for dom in dominios:
                bloco.append(f"0.0.0.0 {dom}")
                bloco.append(f"0.0.0.0 www.{dom}")
            bloco.append(BLOCKLIST_END)
            if linhas_limpas and linhas_limpas[-1].strip() != "":
                linhas_limpas.append("")
            linhas_limpas.extend(bloco)

        hosts_path.write_text("\n".join(linhas_limpas) + "\n", encoding="utf-8")
        logger.info(f"🛡️ Bloqueio de domínios sincronizado ({len(dominios)} domínio(s) ativo(s)).")
    except PermissionError:
        if ultimo_conjunto is None and dominios:
            logger.warning(
                f"⚠️ {len(dominios)} domínio(s) bloqueado(s) recebido(s), mas sem permissão "
                f"de administrador para alterar {hosts_path}."
            )
    except Exception as exc:
        logger.warning(f"Falha ao aplicar blocklist de domínios: {exc}")

    return dominios


def ler_api_key_cache():
    if os.path.exists(ARQUIVO_CONFIG):
        try:
            with open(ARQUIVO_CONFIG, "r") as f:
                dados = json.load(f)
                chave = dados.get("api_key")
                if chave:
                    return chave
        except Exception:
            pass
    return ""


def salvar_config_cache(id_host, mac_address, interface_name, api_key):
    try:
        with open(ARQUIVO_CONFIG, "w") as f:
            json.dump({
                "id_host": id_host,
                "mac_address": mac_address,
                "interface": interface_name,
                "api_key": api_key,
            }, f, indent=2)
    except Exception as e:
        logger.warning(f"Não foi possível salvar cache em {ARQUIVO_CONFIG}: {e}")


def solicitar_nova_agent_key(id_host):
    if not BOOTSTRAP_KEY:
        logger.error("AGENT_BOOTSTRAP_KEY não definida no .env para emitir nova chave.")
        return ""
    headers_bootstrap = {"X-Admin-Bootstrap-Key": BOOTSTRAP_KEY}
    resp_key = requests.post(
        f"{URL_RAIZ}/auth/agent-key",
        json={"id_host": id_host},
        headers=headers_bootstrap,
        timeout=5,
    )
    resp_key.raise_for_status()
    nova_chave = resp_key.json()["api_key"]
    if os.path.exists(ARQUIVO_CONFIG):
        try:
            with open(ARQUIVO_CONFIG, "r") as f:
                dados = json.load(f)
        except Exception:
            dados = {}
    else:
        dados = {}
    dados["id_host"] = id_host
    dados["api_key"] = nova_chave
    with open(ARQUIVO_CONFIG, "w") as f:
        json.dump(dados, f, indent=2)
    return nova_chave
 
# ==========================================
# FUNÇÕES AUXILIARES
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
    
    # Termos comuns em nomes de interfaces virtuais e VPNs para ignorar
    termos_ignorar = [
        'virtualbox', 'vbox', 'vmware', 'vmnet',    # VMs
        'loopback', 'lo',                            # Loopback
        'veth', 'docker', 'br-',                     # Docker
        'virbr', 'qemu', 'vnet',                     # KVM
        'tap', 'tun', 'teredo', 'isatap',            # Tunnels
        'radmin', 'vpn', 'hamachi', 'zerotier',      # VPNs
        'tailscale', 'wireguard', 'openvpn', 'nordlynx',
        'wsl', 'hyper-v', 'vethernet', 'virtual',    # Hyper-V / WSL / Virtuais
        'bluetooth', 'npcap', 'pseudo',              # Outras não-físicas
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
 
 
def aguardar_backend(timeout_total=30, intervalo=1.5):
    """
    Aguarda o servidor FastAPI aceitar conexões TCP antes do auto-registro,
    evitando falhas WinError 10061 quando iniciado em paralelo pelo start-backend.ps1.
    """
    parsed = urlparse(URL_RAIZ)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    inicio = time.monotonic()
    tentativa = 0

    while (time.monotonic() - inicio) < timeout_total:
        tentativa += 1
        try:
            with socket.create_connection((host, port), timeout=1.5):
                if tentativa > 1:
                    logger.info(f"✓ Servidor FastAPI disponível em {host}:{port}.")
                # Pequena pausa para garantir conclusão do lifespan da aplicação
                time.sleep(0.5)
                return True
        except OSError:
            if tentativa == 1:
                logger.info(f"Aguardando servidor FastAPI iniciar em {host}:{port}...")
            time.sleep(intervalo)

    logger.warning(
        f"⚠️ Timeout ({timeout_total}s) aguardando {host}:{port}. "
        "Tentando prosseguir mesmo assim..."
    )
    return False


def auto_registrar():
    """
    Fase 1: Auto-Discovery e Registro do Host na API
    
    Fluxo:
    1. Aguarda o servidor FastAPI ficar acessível
    2. Coleta MAC address real (ativo, físico, com tráfego)
    3. Tenta validar no banco (endpoint /hosts/validar-mac)
    4. Se não existe, registra como novo host
    5. Salva arquivo JSON como cache (opcional, recuperável)
    """
    aguardar_backend()
    interface_name, mac_real = obter_mac_ativo_filtrado()
    
    if not mac_real:
        logger.error("❌ CRÍTICO: Não foi possível obter MAC address válido!")
        logger.error("   Verifique se há interface de rede ativa com tráfego.")
        sys.exit(1)
    
    logger.info(f"MAC Address obtido: {mac_real} (Interface: {interface_name})")

    api_key = ler_api_key_cache()
    headers_bootstrap = {"X-Admin-Bootstrap-Key": BOOTSTRAP_KEY} if BOOTSTRAP_KEY else {}

    if api_key:
        try:
            logger.info("Validando host no banco com chave existente...")
            resp = requests.get(
                f"{URL_BASE}/hosts/validar-mac",
                params={"mac_address": mac_real},
                headers={"X-Agent-Key": api_key},
                timeout=5
            )
            if resp.status_code == 200:
                host_data = resp.json()
                id_host = host_data["id_host"]
                logger.info(f"✓ Host encontrado no banco! ID: {id_host}")
                salvar_config_cache(id_host, mac_real, interface_name, api_key)
                return id_host
            else:
                logger.warning(f"Chave local rejeitada ({resp.status_code}). Solicitando nova credencial via bootstrap...")
                api_key = ""
        except Exception as e:
            logger.warning(f"Erro ao validar com chave existente: {e}")
            api_key = ""

    if not BOOTSTRAP_KEY:
        logger.error("❌ CRÍTICO: Variável AGENT_BOOTSTRAP_KEY não configurada no arquivo .env!")
        logger.error("   Adicione AGENT_BOOTSTRAP_KEY=<chave-secreta> ao .env e reinicie o backend.")
        sys.exit(1)

    try:
        logger.info("Validando host no banco com chave bootstrap...")
        resp = requests.get(
            f"{URL_BASE}/hosts/validar-mac",
            params={"mac_address": mac_real},
            headers=headers_bootstrap,
            timeout=5
        )
        if resp.status_code == 401:
            logger.error("❌ Chave bootstrap rejeitada pelo servidor (401 Unauthorized).")
            logger.error("   Verifique se AGENT_BOOTSTRAP_KEY no .env corresponde à carregada pelo backend.")
            sys.exit(1)
        if resp.status_code == 200:
            host_data = resp.json()
            id_host = host_data["id_host"]
            logger.info(f"✓ Host encontrado no banco! ID: {id_host}")

            api_key = solicitar_nova_agent_key(id_host)
            salvar_config_cache(id_host, mac_real, interface_name, api_key)
            return id_host
    except Exception as e:
        logger.warning(f"Erro ao validar no banco com bootstrap: {e}")

    logger.info("Host não encontrado. Registrando como novo...")

    nome_comercial_cpu = cpuinfo.get_cpu_info()['brand_raw']

    dados_host = {
        "nome": platform.node(),
        "ip": obter_ip_local(),
        "mac_address": mac_real,
        "sistema_operacional": f"{platform.system()} {platform.release()}",
        "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3)),
        "cpu_modelo": str(nome_comercial_cpu),
        "cpu_nucleos": psutil.cpu_count(logical=True),
        "armazenamento_total_gb": round(psutil.disk_usage('/').total / (1024 ** 3)),
        "gpu_modelo": "N/A"
    }

    try:
        resposta = requests.post(
            f"{URL_BASE}/hosts/registrar",
            json=dados_host,
            headers=headers_bootstrap,
            timeout=5
        )
        resposta.raise_for_status()

        novo_id = resposta.json()["id_host"]
        api_key = solicitar_nova_agent_key(novo_id)
        salvar_config_cache(novo_id, mac_real, interface_name, api_key)

        logger.info(f"✓ Host registrado com sucesso! ID: {novo_id}")
        logger.info(f"  Arquivo de cache: {ARQUIVO_CONFIG}")
        return novo_id
    
    except Exception as e:
        logger.error(f"❌ Falha ao registrar na API: {e}")
        logger.error("   Verifique se o servidor FastAPI está rodando em http://127.0.0.1:8000")
        sys.exit(1)
 
 
def conectar_websocket(id_host, api_key=None):
    chave = api_key or ler_api_key_cache()
    atraso = 1
    while True:
        conexao = None
        try:
            if not chave:
                chave = solicitar_nova_agent_key(id_host)
            conexao = websocket.create_connection(
                f"{URL_WEBSOCKET}?id_host={id_host}",
                timeout=10,
            )
            conexao.send(json.dumps({"auth": {"x_agent_key": chave}}))
            resposta_auth = json.loads(conexao.recv())
            if resposta_auth.get("status") != "autenticado":
                msg_erro = resposta_auth.get("mensagem", "WebSocket não autenticado")
                if "x_agent_key" in msg_erro:
                    logger.warning(f"Chave recusada pelo WebSocket ({msg_erro}). Renovando credencial via bootstrap...")
                    try:
                        chave = solicitar_nova_agent_key(id_host)
                        atraso = 1
                    except Exception as err_key:
                        logger.warning(f"Não foi possível renovar chave imediatamente: {err_key}")
                raise RuntimeError(msg_erro)
            logger.info(f"WebSocket conectado para o host {id_host}")
            return conexao
        except (websocket.WebSocketException, OSError, ValueError, RuntimeError) as e:
            if conexao is not None:
                try:
                    conexao.close()
                except (websocket.WebSocketException, OSError):
                    pass
            logger.warning(f"Falha ao conectar WebSocket: {e}. Nova tentativa em {atraso}s")
            time.sleep(atraso)
            atraso = min(atraso * 2, BACKOFF_MAXIMO_SEGUNDOS)


def coletar_e_enviar(id_host):
    """
    Fase 2: Loop contínuo de envio de métricas
    
    Nota: MAC foi validado na inicialização (auto_registrar).
    Se o agente parar e reiniciar, fará a validação novamente.
    """
    logger.info(f"Iniciando envio de métricas (a cada {INTERVALO_SEGUNDOS}s)...\n")
    
    conexao = None
    ultimo_net_io = psutil.net_io_counters()
    ultimo_tempo_net = time.monotonic()
    ultimo_sync_dominios = 0.0
    ultimo_conjunto_dominios = None
    
    while True:
        try:
            agora_sync = time.monotonic()
            if (agora_sync - ultimo_sync_dominios) >= INTERVALO_SYNC_DOMINIOS:
                ultimo_conjunto_dominios = sincronizar_dominios_bloqueados(ultimo_conjunto_dominios)
                ultimo_sync_dominios = agora_sync

            # ========== COLETA MÉTRICAS ==========
            cpu_percentual = psutil.cpu_percent(interval=1)
            ram = psutil.virtual_memory()
            disco = psutil.disk_usage('/')
            total_processos = len(psutil.pids())

            # Taxa de transferência de rede (download e upload em kbps)
            net_io_atual = psutil.net_io_counters()
            tempo_atual_net = time.monotonic()
            delta_tempo = max(tempo_atual_net - ultimo_tempo_net, 0.001)
            delta_bytes_recv = max(net_io_atual.bytes_recv - ultimo_net_io.bytes_recv, 0)
            delta_bytes_sent = max(net_io_atual.bytes_sent - ultimo_net_io.bytes_sent, 0)

            rede_download_kbps = round((delta_bytes_recv * 8) / (delta_tempo * 1000), 2)
            rede_upload_kbps = round((delta_bytes_sent * 8) / (delta_tempo * 1000), 2)

            ultimo_net_io = net_io_atual
            ultimo_tempo_net = tempo_atual_net
            
            # ========== PREPARA E ENVIA ==========
            metricas = [
                {
                    "tipo_metrica": "cpu_uso",
                    "valor": cpu_percentual,
                    "unidade": "percentual"
                },
                {
                    "tipo_metrica": "ram_uso",
                    "valor": ram.percent,
                    "unidade": "percentual"
                },
                {
                    "tipo_metrica": "disco_uso",
                    "valor": disco.percent,
                    "unidade": "percentual"
                },
                {
                    "tipo_metrica": "processos_total",
                    "valor": total_processos,
                    "unidade": "quantidade"
                },
                {
                    "tipo_metrica": "rede_download",
                    "valor": rede_download_kbps,
                    "unidade": "kbps"
                },
                {
                    "tipo_metrica": "rede_upload",
                    "valor": rede_upload_kbps,
                    "unidade": "kbps"
                },
            ]

            batch = {"id_host": id_host, "metricas": metricas}
            while True:
                if conexao is None:
                    conexao = conectar_websocket(id_host)
                try:
                    conexao.send(json.dumps(batch))
                    resposta = json.loads(conexao.recv())
                    if resposta.get("status") != "sucesso":
                        raise RuntimeError(resposta.get("mensagem", "Batch rejeitado"))
                    break
                except (websocket.WebSocketException, OSError, ValueError, RuntimeError) as e:
                    logger.warning(f"Falha no envio do batch: {e}. Reconectando")
                    try:
                        conexao.close()
                    except (websocket.WebSocketException, OSError):
                        pass
                    conexao = None
            
            logger.info(
                f"📡 CPU: {cpu_percentual:5.1f}% | "
                f"RAM: {ram.percent:5.1f}% | "
                f"Disco: {disco.percent:5.1f}% | "
                f"Processos: {total_processos:4d} | "
                f"↓ {rede_download_kbps:7.1f} kbps | "
                f"↑ {rede_upload_kbps:7.1f} kbps"
            )
            
        except Exception as e:
            logger.error(f"❌ Erro ao enviar métricas: {e}")

        time.sleep(INTERVALO_SEGUNDOS)
 
 
# ==========================================
# MAIN
# ==========================================
if __name__ == "__main__":
    logger.info("="*70)
    logger.info("  INICIANDO AGENTE INSIGHTUTIL")
    logger.info("="*70)
    logger.info(f"Configuração: API_BASE_URL={URL_BASE}")
    logger.info(f"Cache: {ARQUIVO_CONFIG}\n")
    
    try:
        meu_id = auto_registrar()
        logger.info("")
        coletar_e_enviar(meu_id)
    
    except KeyboardInterrupt:
        logger.info("\n\n⏹️  Agente interrompido pelo usuário.")
        sys.exit(0)
    
    except Exception as e:
        logger.error(f"\n❌ ERRO CRÍTICO: {e}")
        sys.exit(1)