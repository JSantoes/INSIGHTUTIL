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
import hashlib
import socket
import logging
import platform
import threading
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv
import certifi
import psutil
import requests
import websocket

try:
    import winreg
except ImportError:
    winreg = None

_ACTIVE_WS_LOCK = threading.Lock()
_ACTIVE_WS = None
LAST_ORG_INFO = {"id_org": None, "organizacao_nome": None}


def _obter_modelo_cpu() -> str:
    """
    Obtém o nome comercial da CPU sem spawnar subprocessos (evita fork-bomb
    de py-cpuinfo em executáveis congelados Windows/MSI via cx_Freeze).
    """
    if winreg is not None:
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                val, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                if val and str(val).strip():
                    return str(val).strip()[:100]
        except OSError:
            pass
    try:
        if os.path.isfile("/proc/cpuinfo"):
            for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.lower().startswith("model name") and ":" in line:
                    return line.split(":", 1)[1].strip()[:100]
    except OSError:
        pass
    return (platform.processor() or platform.machine() or "CPU Desconhecida").strip()[:100]


def encerrar_conexao_ativa() -> None:
    """Envia aviso explícito de desconexão e fecha o WebSocket ativo imediatamente."""
    global _ACTIVE_WS
    with _ACTIVE_WS_LOCK:
        ws = _ACTIVE_WS
        _ACTIVE_WS = None
    if ws is not None:
        try:
            ws.send(json.dumps({"action": "disconnect"}))
        except Exception:
            pass
        try:
            ws.close()
        except Exception:
            pass

if getattr(sys, "frozen", False):
    _local_app = os.getenv("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    AGENT_DATA_DIR = Path(os.getenv("INSIGHTUTIL_AGENT_DATA_DIR") or (Path(_local_app) / "InsightUtilAgente"))
    AGENT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    load_dotenv(AGENT_DATA_DIR / ".env", override=False, encoding="utf-8")
    load_dotenv(Path(sys.executable).resolve().parent / ".env", override=False, encoding="utf-8")
else:
    raiz_projeto = Path(__file__).resolve().parents[2]
    _override_dir = os.getenv("INSIGHTUTIL_AGENT_DATA_DIR")
    AGENT_DATA_DIR = Path(_override_dir) if _override_dir else Path(os.path.dirname(os.path.abspath(__file__)))
    AGENT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    load_dotenv(raiz_projeto / ".env", override=False, encoding="utf-8")
load_dotenv(override=False)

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
ARQUIVO_SETTINGS = str(AGENT_DATA_DIR / "agente_settings.json")
ARQUIVO_CONFIG = str(AGENT_DATA_DIR / "agente_config.json")
INTERVALO_SEGUNDOS = 2
INTERVALO_SYNC_DOMINIOS = 30
BACKOFF_MAXIMO_SEGUNDOS = 30
BLOCKLIST_START = "# >>> INSIGHTUTIL-BLOCKLIST-START >>>"
BLOCKLIST_END = "# <<< INSIGHTUTIL-BLOCKLIST-END <<<"

URL_BASE = "http://localhost:8000/api/v1"
URL_RAIZ = "http://localhost:8000"
BOOTSTRAP_KEY = ""
URL_WEBSOCKET = "ws://localhost:8000/ws/agente"


def _normalizar_api_base(raw_url: str) -> str:
    url = (raw_url or "http://localhost:8000").strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        url = f"http://{url}"
    if not url.endswith("/api/v1"):
        url = f"{url}/api/v1"
    return url


def recarregar_configuracoes(api_base_url: str | None = None, bootstrap_key: str | None = None):
    """Recarrega URL da instância e bootstrap key (settings.json > parâmetros > env)."""
    global URL_BASE, URL_RAIZ, BOOTSTRAP_KEY, URL_WEBSOCKET

    cfg_file_url = None
    cfg_file_key = None
    try:
        if os.path.exists(ARQUIVO_SETTINGS):
            with open(ARQUIVO_SETTINGS, "r", encoding="utf-8") as f:
                data = json.load(f)
                cfg_file_url = data.get("api_base_url") or data.get("server_url")
                cfg_file_key = data.get("bootstrap_key")
    except Exception:
        pass

    raw_url = api_base_url or cfg_file_url or os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")
    URL_BASE = _normalizar_api_base(raw_url)
    URL_RAIZ = URL_BASE.split("/api/v1", 1)[0]
    BOOTSTRAP_KEY = (
        bootstrap_key
        if bootstrap_key is not None
        else (cfg_file_key if cfg_file_key is not None else os.getenv("AGENT_BOOTSTRAP_KEY", ""))
    ).strip()
    ws_base = URL_RAIZ.replace("https://", "wss://", 1).replace("http://", "ws://", 1)
    URL_WEBSOCKET = f"{ws_base}/ws/agente"
    return {
        "api_base_url": URL_BASE,
        "server_url": URL_RAIZ,
        "bootstrap_key": BOOTSTRAP_KEY,
        "ws_url": URL_WEBSOCKET,
    }


recarregar_configuracoes()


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


def _bootstrap_fingerprint() -> str:
    """Identificador curto da combinação URL + chave de vínculo ativa."""
    raw = f"{URL_BASE.strip().lower()}|{BOOTSTRAP_KEY.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def ler_cache_config() -> dict:
    if os.path.exists(ARQUIVO_CONFIG):
        try:
            with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def ler_api_key_cache():
    return ler_cache_config().get("api_key") or ""


def salvar_config_cache(id_host, mac_address, interface_name, api_key):
    try:
        with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
            json.dump({
                "id_host": id_host,
                "mac_address": mac_address,
                "interface": interface_name,
                "api_key": api_key,
                "bootstrap_fp": _bootstrap_fingerprint(),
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
        timeout=35,
    )
    resp_key.raise_for_status()
    nova_chave = resp_key.json()["api_key"]
    dados = ler_cache_config()
    dados["id_host"] = id_host
    dados["api_key"] = nova_chave
    dados["bootstrap_fp"] = _bootstrap_fingerprint()
    with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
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


def auto_registrar(raise_on_error: bool = False):
    """
    Fase 1: Auto-Discovery e Registro do Host na API
    
    Fluxo:
    1. Aguarda o servidor FastAPI ficar acessível
    2. Coleta MAC address real (ativo, físico, com tráfego)
    3. Tenta validar no banco (endpoint /hosts/validar-mac)
    4. Se não existe, registra como novo host
    5. Salva arquivo JSON como cache (opcional, recuperável)
    """
    def _fail(msg: str):
        logger.error(msg)
        if raise_on_error:
            raise RuntimeError(msg)
        sys.exit(1)

    aguardar_backend()
    interface_name, mac_real = obter_mac_ativo_filtrado()
    
    if not mac_real:
        _fail("Não foi possível obter MAC address válido. Verifique se há interface de rede ativa com tráfego.")
    
    logger.info(f"MAC Address obtido: {mac_real} (Interface: {interface_name})")

    cache_cfg = ler_cache_config()
    api_key = cache_cfg.get("api_key") or ""
    cached_fp = cache_cfg.get("bootstrap_fp") or ""
    current_fp = _bootstrap_fingerprint()
    headers_bootstrap = {"X-Admin-Bootstrap-Key": BOOTSTRAP_KEY} if BOOTSTRAP_KEY else {}

    # Se o usuário alterou a chave de vínculo ou a URL do servidor, ignora o cache antigo
    # para garantir que o host seja vinculado à nova organização / conta Admin.
    if BOOTSTRAP_KEY and api_key and cached_fp != current_fp:
        logger.info("Nova chave de vínculo ou URL detectada. Reautenticando dispositivo na organização...")
        api_key = ""

    if api_key:
        try:
            logger.info("Validando host no banco com chave existente...")
            resp = requests.get(
                f"{URL_BASE}/hosts/validar-mac",
                params={"mac_address": mac_real},
                headers={"X-Agent-Key": api_key},
                timeout=35
            )
            if resp.status_code == 200:
                host_data = resp.json()
                id_host = host_data["id_host"]
                LAST_ORG_INFO["id_org"] = host_data.get("id_org")
                LAST_ORG_INFO["organizacao_nome"] = host_data.get("organizacao_nome")
                logger.info(f"✓ Host encontrado no banco! ID: {id_host} (Org: {LAST_ORG_INFO['organizacao_nome'] or LAST_ORG_INFO['id_org']})")
                salvar_config_cache(id_host, mac_real, interface_name, api_key)
                return id_host
            else:
                logger.warning(f"Chave local rejeitada ({resp.status_code}). Solicitando nova credencial via bootstrap...")
                api_key = ""
        except Exception as e:
            logger.warning(f"Erro ao validar com chave existente: {e}")
            api_key = ""

    if not BOOTSTRAP_KEY:
        _fail("Chave de vínculo / AGENT_BOOTSTRAP_KEY não configurada.")

    try:
        logger.info("Validando host no banco com chave bootstrap...")
        resp = requests.get(
            f"{URL_BASE}/hosts/validar-mac",
            params={"mac_address": mac_real},
            headers=headers_bootstrap,
            timeout=35
        )
        if resp.status_code == 401:
            _fail("Chave de vínculo / bootstrap rejeitada pelo servidor (401 Unauthorized).")
        if resp.status_code == 200:
            host_data = resp.json()
            id_host = host_data["id_host"]
            LAST_ORG_INFO["id_org"] = host_data.get("id_org")
            LAST_ORG_INFO["organizacao_nome"] = host_data.get("organizacao_nome")
            logger.info(f"✓ Host encontrado no banco! ID: {id_host} (Org: {LAST_ORG_INFO['organizacao_nome'] or LAST_ORG_INFO['id_org']})")

            api_key = solicitar_nova_agent_key(id_host)
            salvar_config_cache(id_host, mac_real, interface_name, api_key)
            return id_host
    except RuntimeError:
        raise
    except Exception as e:
        logger.warning(f"Erro ao validar no banco com bootstrap: {e}")

    logger.info("Host não encontrado. Registrando como novo...")

    nome_comercial_cpu = _obter_modelo_cpu()
    disco_raiz = (os.getenv("SystemDrive", "C:") + "\\") if platform.system().lower() == "windows" else "/"

    dados_host = {
        "nome": platform.node(),
        "ip": obter_ip_local(),
        "mac_address": mac_real,
        "sistema_operacional": f"{platform.system()} {platform.release()}",
        "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3)),
        "cpu_modelo": str(nome_comercial_cpu),
        "cpu_nucleos": psutil.cpu_count(logical=True),
        "armazenamento_total_gb": round(psutil.disk_usage(disco_raiz).total / (1024 ** 3)),
        "gpu_modelo": "N/A"
    }

    try:
        resposta = requests.post(
            f"{URL_BASE}/hosts/registrar",
            json=dados_host,
            headers=headers_bootstrap,
            timeout=35
        )
        resposta.raise_for_status()

        resp_json = resposta.json()
        novo_id = resp_json["id_host"]
        LAST_ORG_INFO["id_org"] = resp_json.get("id_org")
        LAST_ORG_INFO["organizacao_nome"] = resp_json.get("organizacao_nome")
        api_key = solicitar_nova_agent_key(novo_id)
        salvar_config_cache(novo_id, mac_real, interface_name, api_key)

        logger.info(f"✓ Host registrado com sucesso! ID: {novo_id}")
        logger.info(f"  Arquivo de cache: {ARQUIVO_CONFIG}")
        return novo_id
    
    except Exception as e:
        _fail(f"Falha ao registrar na API ({URL_BASE}): {e}")
 
 
def conectar_websocket(id_host, api_key=None, stop_event=None):
    chave = api_key or ler_api_key_cache()
    atraso = 1
    while not (stop_event and stop_event.is_set()):
        conexao = None
        try:
            if not chave:
                chave = solicitar_nova_agent_key(id_host)
            ws_kwargs = {"timeout": 30}
            if URL_WEBSOCKET.startswith("wss://"):
                ws_kwargs["sslopt"] = {"ca_certs": certifi.where()}
            conexao = websocket.create_connection(
                f"{URL_WEBSOCKET}?id_host={id_host}",
                **ws_kwargs,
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
            with _ACTIVE_WS_LOCK:
                global _ACTIVE_WS
                _ACTIVE_WS = conexao
            return conexao
        except (websocket.WebSocketException, OSError, ValueError, RuntimeError) as e:
            if conexao is not None:
                try:
                    conexao.close()
                except (websocket.WebSocketException, OSError):
                    pass
            logger.warning(f"Falha ao conectar WebSocket: {e}. Nova tentativa em {atraso}s")
            if stop_event:
                if stop_event.wait(atraso):
                    return None
            else:
                time.sleep(atraso)
            atraso = min(atraso * 2, BACKOFF_MAXIMO_SEGUNDOS)
    return None


def coletar_e_enviar(id_host, stop_event=None, status_callback=None):
    """
    Fase 2: Loop contínuo de envio de métricas.
    Aceita stop_event (threading.Event) e status_callback(dict) para uso via GUI/MSI.
    
    Nota: MAC foi validado na inicialização (auto_registrar).
    Se o agente parar e reiniciar, fará a validação novamente.
    """
    logger.info(f"Iniciando envio de métricas (a cada {INTERVALO_SEGUNDOS}s)...\n")
    
    conexao = None
    ultimo_net_io = psutil.net_io_counters()
    ultimo_tempo_net = time.monotonic()
    ultimo_sync_dominios = 0.0
    ultimo_conjunto_dominios = None
    disco_raiz = (os.getenv("SystemDrive", "C:") + "\\") if platform.system().lower() == "windows" else "/"
    
    try:
        while not (stop_event and stop_event.is_set()):
            try:
                agora_sync = time.monotonic()
                if (agora_sync - ultimo_sync_dominios) >= INTERVALO_SYNC_DOMINIOS:
                    ultimo_conjunto_dominios = sincronizar_dominios_bloqueados(ultimo_conjunto_dominios)
                    ultimo_sync_dominios = agora_sync

                # ========== COLETA MÉTRICAS ==========
                cpu_percentual = psutil.cpu_percent(interval=1)
                ram = psutil.virtual_memory()
                disco = psutil.disk_usage(disco_raiz)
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
                while not (stop_event and stop_event.is_set()):
                    if conexao is None:
                        if status_callback:
                            status_callback({"estado": "conectando", "id_host": id_host})
                        conexao = conectar_websocket(id_host, stop_event=stop_event)
                        if conexao is None:
                            break
                    try:
                        conexao.send(json.dumps(batch))
                        resposta = json.loads(conexao.recv())
                        if resposta.get("status") != "sucesso":
                            raise RuntimeError(resposta.get("mensagem", "Batch rejeitado"))
                        break
                    except (websocket.WebSocketException, OSError, ValueError, RuntimeError) as e:
                        logger.warning(f"Falha no envio do batch: {e}. Reconectando")
                        if status_callback:
                            status_callback({"estado": "reconectando", "id_host": id_host, "erro": str(e)})
                        try:
                            conexao.close()
                        except (websocket.WebSocketException, OSError):
                            pass
                        conexao = None
                        if stop_event and stop_event.wait(2):
                            break
                
                if status_callback and not (stop_event and stop_event.is_set()):
                    status_callback({
                        "estado": "conectado",
                        "id_host": id_host,
                        "cpu": cpu_percentual,
                        "ram": ram.percent,
                        "disco": disco.percent,
                        "processos": total_processos,
                        "download_kbps": rede_download_kbps,
                        "upload_kbps": rede_upload_kbps,
                    })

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
                if status_callback:
                    status_callback({"estado": "erro", "id_host": id_host, "erro": str(e)})

            if stop_event:
                if stop_event.wait(INTERVALO_SEGUNDOS):
                    break
            else:
                time.sleep(INTERVALO_SEGUNDOS)
    finally:
        encerrar_conexao_ativa()
        if conexao is not None:
            try:
                conexao.close()
            except Exception:
                pass
 
 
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