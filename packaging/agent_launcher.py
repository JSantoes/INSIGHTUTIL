"""
InsightUtil Agente — Configurador Gráfico e Launcher Windows (MSI)

Executável principal de `InsightUtil-Agente.msi`:
- Permite configurar a URL da instância InsightUtil e a AGENT_BOOTSTRAP_KEY
- Opção de iniciar automaticamente com o Windows (HKCU Run)
- Registra o dispositivo via MAC address e envia telemetria em tempo real via WebSocket
- Exibe status da conexão, ID do host e métricas ao vivo (CPU, RAM, Disco, Rede)
"""

import ctypes
import importlib.util
import json
import logging
import multiprocessing
import os
import ssl
import sys
import threading
import time
import urllib.request
from pathlib import Path

import certifi
import tkinter as tk
from tkinter import messagebox, scrolledtext

try:
    import winreg
except ImportError:
    winreg = None

_SINGLE_INSTANCE_MUTEX = None


def _focus_existing_window(title_prefix: str) -> None:
    if os.name != "nt":
        return
    try:
        user32 = ctypes.windll.user32
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        SW_RESTORE = 9

        def _cb(hwnd, _lparam):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if buf.value.startswith(title_prefix):
                    user32.ShowWindow(hwnd, SW_RESTORE)
                    user32.SetForegroundWindow(hwnd)
                    return False
            return True

        user32.EnumWindows(WNDENUMPROC(_cb), 0)
    except Exception:
        pass


def _acquire_single_instance(mutex_name: str, title_prefix: str) -> bool:
    """Garante que apenas UMA janela do Agente rode simultaneamente na máquina."""
    global _SINGLE_INSTANCE_MUTEX
    if os.name != "nt":
        return True
    try:
        kernel32 = ctypes.windll.kernel32
        ERROR_ALREADY_EXISTS = 183
        handle = kernel32.CreateMutexW(None, False, mutex_name)
        if not handle:
            return True
        if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            _focus_existing_window(title_prefix)
            return False
        _SINGLE_INSTANCE_MUTEX = handle
        return True
    except Exception:
        return True

_BASE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

# Cores Terminal Dark
BG_BODY = "#0a0d10"
BG_CARD = "#12171d"
BG_INPUT = "#0b0e12"
BORDER = "#232c38"
LIME = "#a3e635"
LIME_DARK = "#263814"
TEXT_PRIMARY = "#f3f4f6"
TEXT_SECONDARY = "#9ca3af"
DANGER = "#f87171"
WARNING = "#fbbf24"

RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "InsightUtilAgente"


def _get_agent_data_dir() -> Path:
    if os.name == "nt":
        local_app = os.getenv("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        d = Path(os.getenv("INSIGHTUTIL_AGENT_DATA_DIR") or (Path(local_app) / "InsightUtilAgente"))
    else:
        d = Path.home() / ".insightutil_agente"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load_agent_module():
    candidates = [
        _BASE_DIR / "app" / "services" / "agenteV0.2.py",
        _BASE_DIR / "agenteV0.2.py",
    ]
    for path in candidates:
        if path.is_file():
            spec = importlib.util.spec_from_file_location("insightutil_agente_mod", str(path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise FileNotFoundError("Módulo agenteV0.2.py não encontrado na instalação.")


def _set_windows_autostart(enabled: bool) -> None:
    if winreg is None:
        return
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}" --minimized'
                else:
                    cmd = f'"{sys.executable}" "{Path(__file__).resolve()}" --minimized'
                winreg.SetValueEx(key, RUN_VALUE_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


def _is_windows_autostart_enabled() -> bool:
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, RUN_VALUE_NAME)
            return True
    except OSError:
        return False


def _read_default_config() -> dict:
    for candidate in (_BASE_DIR / "default_config.json", _BASE_DIR / "packaging" / "default_config.json"):
        if candidate.is_file():
            try:
                return json.loads(candidate.read_text(encoding="utf-8"))
            except Exception:
                return {}
    return {}


class InsightUtilAgentGUI:
    def __init__(self, root: tk.Tk, start_minimized: bool = False):
        self.root = root
        self.root.title("InsightUtil Agente v1.1.0 — Telemetria em Tempo Real")
        self.root.geometry("640x560")
        self.root.minsize(580, 500)
        self.root.configure(bg=BG_BODY)

        ico_path = _BASE_DIR / "assets" / "insightutil.ico"
        if not ico_path.is_file():
            ico_path = _BASE_DIR / "packaging" / "assets" / "insightutil.ico"
        if ico_path.is_file():
            try:
                self.root.iconbitmap(str(ico_path))
            except Exception:
                pass

        self.data_dir = _get_agent_data_dir()
        self.settings_path = self.data_dir / "agente_settings.json"
        self.stop_event = threading.Event()
        self.worker_thread: threading.Thread | None = None
        self.running = False
        self.agent_mod = None

        defaults = _read_default_config()
        saved = self._read_settings()
        default_url = (defaults.get("server_url") or "http://localhost:8000").strip()
        default_key = (defaults.get("bootstrap_key") or "").strip()

        self.var_server_url = tk.StringVar(value=saved.get("server_url") or default_url)
        self.var_bootstrap_key = tk.StringVar(value=saved.get("bootstrap_key") or default_key)
        # Se a chave do Oráculo já veio embutida no MSI e é o primeiro uso, habilita autostart por padrão
        default_autostart = _is_windows_autostart_enabled() or (not saved and bool(default_key))
        self.var_autostart = tk.BooleanVar(value=saved.get("autostart", default_autostart))

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        if self.var_server_url.get().strip() and self.var_bootstrap_key.get().strip():
            self.start_agent()
            if start_minimized:
                self.root.iconify()

    def _read_settings(self) -> dict:
        try:
            if self.settings_path.is_file():
                return json.loads(self.settings_path.read_text(encoding="utf-8"))
        except Exception:
            pass
        return {}

    def _save_settings(self) -> dict:
        previous = self._read_settings()
        raw_url = self.var_server_url.get().strip().rstrip("/")
        if raw_url and not raw_url.startswith(("http://", "https://")):
            raw_url = f"http://{raw_url}"
        if raw_url.endswith("/api/v1"):
            raw_url = raw_url[:-7]
        data = {
            "server_url": raw_url or "http://localhost:8000",
            "api_base_url": f"{raw_url or 'http://localhost:8000'}/api/v1",
            "bootstrap_key": self.var_bootstrap_key.get().strip(),
            "autostart": bool(self.var_autostart.get()),
        }
        # Se a URL ou a chave de vínculo mudou, limpa o cache antigo de X-Agent-Key
        # para garantir que o dispositivo se vincule imediatamente à nova conta/organização.
        if (
            previous.get("server_url") != data["server_url"]
            or previous.get("bootstrap_key") != data["bootstrap_key"]
        ):
            cache_file = self.data_dir / "agente_config.json"
            if cache_file.is_file():
                try:
                    cache_file.unlink()
                except OSError:
                    pass
        self.settings_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        _set_windows_autostart(data["autostart"])
        return data

    def _make_entry(self, parent, textvariable, show="", width=44):
        return tk.Entry(
            parent,
            textvariable=textvariable,
            show=show,
            width=width,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=LIME,
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=LIME,
            font=("Consolas", 10),
        )

    def _make_button(self, parent, text, command, primary=False, danger=False):
        if primary:
            bg, fg, active = LIME_DARK, LIME, "#35511a"
        elif danger:
            bg, fg, active = "#3b1518", DANGER, "#571d22"
        else:
            bg, fg, active = BG_CARD, TEXT_PRIMARY, "#1b2430"
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active,
            activeforeground=fg,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            font=("Consolas", 10, "bold"),
            highlightthickness=1,
            highlightbackground=LIME if primary else (DANGER if danger else BORDER),
        )

    def _build_ui(self):
        main = tk.Frame(self.root, bg=BG_BODY)
        main.pack(fill="both", expand=True, padx=18, pady=16)

        tk.Label(main, text="// AGENTE DE TELEMETRIA WINDOWS · v1.1.0", bg=BG_BODY, fg=LIME, font=("Consolas", 10, "bold")).pack(anchor="w")
        tk.Label(main, text="InsightUtil Agente_", bg=BG_BODY, fg=TEXT_PRIMARY, font=("Consolas", 18, "bold")).pack(anchor="w", pady=(2, 10))

        # Card Conexão
        card = tk.Frame(main, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER, padx=14, pady=12)
        card.pack(fill="x", pady=(0, 10))

        tk.Label(card, text="URL da Instância InsightUtil (ex.: https://seu-app.onrender.com ou http://192.168.10.5:8000):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).pack(anchor="w")
        self._make_entry(card, self.var_server_url, width=56).pack(fill="x", pady=(3, 8))

        tk.Label(card, text="Chave de Vínculo da Organização / Bootstrap (obtida em Configurações -> Instaladores MSI):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).pack(anchor="w")
        self._make_entry(card, self.var_bootstrap_key, show="*", width=56).pack(fill="x", pady=(3, 8))

        tk.Checkbutton(
            card,
            text="Iniciar automaticamente com o Windows (minimizado)",
            variable=self.var_autostart,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            activebackground=BG_CARD,
            activeforeground=LIME,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 8))

        btn_row = tk.Frame(card, bg=BG_CARD)
        btn_row.pack(fill="x")
        self.btn_connect = self._make_button(btn_row, "Salvar e Conectar", self.toggle_agent, primary=True)
        self.btn_connect.pack(side="left", padx=(0, 8))
        self._make_button(btn_row, "Testar Conexão", self.test_connection).pack(side="left")

        # Card Telemetria ao vivo
        tel = tk.Frame(main, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER, padx=14, pady=10)
        tel.pack(fill="x", pady=(0, 10))

        self.lbl_status = tk.Label(tel, text="● Desconectado", bg=BG_CARD, fg=WARNING, font=("Consolas", 11, "bold"))
        self.lbl_status.pack(anchor="w", pady=(0, 6))

        self.lbl_metrics = tk.Label(
            tel,
            text="CPU: — | RAM: — | Disco: — | Processos: — | ↓ — | ↑ —",
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            font=("Consolas", 9),
        )
        self.lbl_metrics.pack(anchor="w")

        # Log
        tk.Label(main, text="// EVENTOS DO AGENTE", bg=BG_BODY, fg=LIME, font=("Consolas", 9, "bold")).pack(anchor="w", pady=(2, 4))
        self.log_box = scrolledtext.ScrolledText(
            main,
            height=11,
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            font=("Consolas", 9),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        self.log_box.pack(fill="both", expand=True)

    def _log(self, msg: str):
        def _append():
            if self.log_box.winfo_exists():
                self.log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n")
                self.log_box.see("end")
        self.root.after(0, _append)

    def _set_status(self, text: str, color: str):
        def _upd():
            if self.lbl_status.winfo_exists():
                self.lbl_status.configure(text=text, fg=color)
        self.root.after(0, _upd)

    def _on_telemetry_update(self, info: dict):
        estado = info.get("estado")
        id_host = info.get("id_host")
        if estado == "conectado":
            self._set_status(f"● Conectado à Instância (Host #{id_host})", LIME)
            txt = (
                f"CPU: {info.get('cpu', 0):.1f}% | RAM: {info.get('ram', 0):.1f}% | "
                f"Disco: {info.get('disco', 0):.1f}% | Proc: {info.get('processos', 0)} | "
                f"↓ {info.get('download_kbps', 0):.1f} kbps | ↑ {info.get('upload_kbps', 0):.1f} kbps"
            )
            self.root.after(0, lambda t=txt: self.lbl_metrics.configure(text=t) if self.lbl_metrics.winfo_exists() else None)
        elif estado == "reconectando":
            self._set_status("● Reconectando...", WARNING)
            self._log(f"Reconectando WebSocket: {info.get('erro', '')}")
        elif estado == "erro":
            self._set_status("● Erro na coleta/envio", DANGER)
            self._log(f"Erro: {info.get('erro', '')}")

    def test_connection(self):
        cfg = self._save_settings()
        url = f"{cfg['server_url']}/api/v1/health"
        self._log(f"Testando conexão em {url} (serviços gratuitos podem levar até 30s para despertar)...")

        def _probe():
            try:
                ctx = ssl.create_default_context(cafile=certifi.where()) if url.startswith("https://") else None
                with urllib.request.urlopen(url, timeout=35, context=ctx) as resp:
                    if resp.status == 200:
                        self._log(f"[OK] Instância acessível em {cfg['server_url']}")
                        self.root.after(
                            0,
                            lambda: messagebox.showinfo(
                                "Conexão OK",
                                f"Servidor InsightUtil acessível em:\n{cfg['server_url']}",
                            ),
                        )
                        return
            except Exception as exc:
                self._log(f"[ERRO] Falha ao acessar {url}: {exc}")
                self.root.after(
                    0,
                    lambda e=exc: messagebox.showerror(
                        "Sem conexão",
                        f"Não foi possível conectar em {cfg['server_url']}:\n\n{e}",
                    ),
                )

        threading.Thread(target=_probe, daemon=True).start()

    def toggle_agent(self):
        if self.running:
            self.stop_agent()
        else:
            self.start_agent()

    def start_agent(self):
        cfg = self._save_settings()
        if not cfg["bootstrap_key"]:
            messagebox.showwarning(
                "Chave obrigatória",
                "Informe a AGENT_BOOTSTRAP_KEY da sua instância (disponível no painel em Configurações -> Instaladores MSI).",
            )
            return

        self.stop_event.clear()
        self.running = True
        self.btn_connect.configure(text="Desconectar", bg="#3b1518", fg=DANGER, highlightbackground=DANGER)
        self._set_status("● Registrando dispositivo...", WARNING)
        self._log(f"Conectando em {cfg['server_url']}...")

        def _worker():
            try:
                if self.agent_mod is None:
                    self.agent_mod = _load_agent_module()
                self.agent_mod.recarregar_configuracoes(
                    api_base_url=cfg["api_base_url"],
                    bootstrap_key=cfg["bootstrap_key"],
                )
                host_id = self.agent_mod.auto_registrar(raise_on_error=True)
                org_info = getattr(self.agent_mod, "LAST_ORG_INFO", {}) or {}
                org_label = org_info.get("organizacao_nome") or (f"#{org_info['id_org']}" if org_info.get("id_org") else "padrão")
                self._log(f"Dispositivo vinculado com sucesso (Host #{host_id} | Organização: {org_label}). Iniciando telemetria em tempo real...")
                self.agent_mod.coletar_e_enviar(
                    host_id,
                    stop_event=self.stop_event,
                    status_callback=self._on_telemetry_update,
                )
            except Exception as exc:
                self._log(f"[ERRO] {exc}")
                self._set_status("● Falha ao conectar", DANGER)
            finally:
                self.running = False
                self.root.after(0, self._reset_connect_btn)

        self.worker_thread = threading.Thread(target=_worker, daemon=True)
        self.worker_thread.start()

    def _reset_connect_btn(self):
        if self.btn_connect.winfo_exists():
            self.btn_connect.configure(text="Salvar e Conectar", bg=LIME_DARK, fg=LIME, highlightbackground=LIME)

    def stop_agent(self):
        self.stop_event.set()
        if self.agent_mod is not None and hasattr(self.agent_mod, "encerrar_conexao_ativa"):
            threading.Thread(target=self.agent_mod.encerrar_conexao_ativa, daemon=True).start()
        self.running = False
        self._set_status("● Desconectado", WARNING)
        self._reset_connect_btn()
        self._log("Agente desconectado pelo usuário.")

    def on_close(self):
        self.stop_event.set()
        if self.agent_mod is not None and hasattr(self.agent_mod, "encerrar_conexao_ativa"):
            try:
                self.agent_mod.encerrar_conexao_ativa()
            except Exception:
                pass
        self.root.destroy()


def main():
    multiprocessing.freeze_support()
    if not _acquire_single_instance("Local\\InsightUtilAgente_SingleInstance_v1", "InsightUtil Agente"):
        sys.exit(0)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    start_minimized = "--minimized" in sys.argv
    root = tk.Tk()
    InsightUtilAgentGUI(root, start_minimized=start_minimized)
    root.mainloop()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
