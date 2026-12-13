"""
InsightUtil — Assistente de Primeiro Uso e Launcher da Instância Windows (MSI)

Executável principal de `InsightUtil-Setup.msi`:
1. No primeiro uso (ou ao clicar em "Reconfigurar"), abre um assistente gráfico para:
   - Configurar PostgreSQL (local ou remoto) com teste real de conexão
   - Gerar chaves de segurança (SECRET_KEY, AGENT_BOOTSTRAP_KEY, ADMIN_BOOTSTRAP_KEY)
   - Executar automaticamente as migrations Alembic (`upgrade head`)
   - Criar o usuário Super-Admin inicial
2. Inicia o servidor FastAPI (Uvicorn) servindo a API, WebSockets, Downloads MSI e
   a interface Vue 3 compilada (dist/) na porta configurada, abrindo o navegador.
3. Permite opcionalmente rodar o Agente local junto com a instância.
"""

import ctypes
import importlib.util
import json
import logging
import multiprocessing
import os
import secrets
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

import bcrypt
import certifi
import psycopg2
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

# Garante importação do pacote app tanto em dev quanto congelado
_BASE_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

from app.core.runtime_paths import (
    get_alembic_ini_path,
    get_alembic_script_dir,
    get_app_base_dir,
    get_env_file_path,
    load_app_env,
)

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


def _read_default_config() -> dict:
    for candidate in (get_app_base_dir() / "default_config.json", _BASE_DIR / "packaging" / "default_config.json"):
        if candidate.is_file():
            try:
                return json.loads(candidate.read_text(encoding="utf-8"))
            except Exception:
                return {}
    return {}


def _detect_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def _read_env_dict(env_path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not env_path.is_file():
        return data
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        clean = line.strip()
        if not clean or clean.startswith("#") or "=" not in clean:
            continue
        k, v = clean.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def _write_env_dict(env_path: Path, values: dict[str, str]) -> None:
    env_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# InsightUtil — Configuração da Instância (gerado pelo Assistente)",
        "",
    ]
    for key, val in values.items():
        lines.append(f"{key}={val}")
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _parse_pg_url(url: str) -> dict[str, str]:
    defaults = {
        "host": "localhost",
        "port": "5432",
        "db": "insightutil",
        "user": "postgres",
        "password": "",
    }
    if not url:
        return defaults
    try:
        norm = url.replace("postgresql+asyncpg://", "postgresql://").replace("postgresql+psycopg2://", "postgresql://")
        parsed = urllib.parse.urlparse(norm)
        return {
            "host": parsed.hostname or defaults["host"],
            "port": str(parsed.port or defaults["port"]),
            "db": (parsed.path or "").lstrip("/") or defaults["db"],
            "user": urllib.parse.unquote(parsed.username or defaults["user"]),
            "password": urllib.parse.unquote(parsed.password or ""),
        }
    except Exception:
        return defaults


def _build_pg_urls(host: str, port: str, db_name: str, user: str, password: str) -> tuple[str, str]:
    u = urllib.parse.quote_plus(user.strip())
    p = urllib.parse.quote_plus(password)
    h = host.strip() or "localhost"
    pt = port.strip() or "5432"
    db = db_name.strip() or "insightutil"
    async_url = f"postgresql+asyncpg://{u}:{p}@{h}:{pt}/{db}"
    sync_url = f"postgresql+psycopg2://{u}:{p}@{h}:{pt}/{db}"
    return async_url, sync_url


def _run_migrations(sync_db_url: str, log_fn) -> None:
    from alembic import command
    from alembic.config import Config

    ini_path = get_alembic_ini_path()
    script_dir = get_alembic_script_dir()
    if not ini_path.is_file() or not script_dir.is_dir():
        raise RuntimeError(f"Arquivos do Alembic não encontrados em {get_app_base_dir()}.")

    os.environ["DATABASE_URL"] = sync_db_url.replace("psycopg2", "asyncpg")
    cfg = Config(str(ini_path))
    cfg.set_main_option("script_location", str(script_dir))
    cfg.set_main_option("sqlalchemy.url", sync_db_url)
    log_fn("Aplicando migrations do banco de dados (alembic upgrade head)...")
    command.upgrade(cfg, "head")
    log_fn("Migrations aplicadas com sucesso!")


def _ensure_super_admin(
    host: str,
    port: str,
    db_name: str,
    user: str,
    password: str,
    admin_nome: str,
    admin_email: str,
    admin_senha: str,
    agent_bootstrap_key: str,
    log_fn,
) -> None:
    import hashlib
    email_norm = admin_email.strip().lower()
    if not email_norm or not admin_senha:
        return
    conn = psycopg2.connect(host=host, port=int(port), dbname=db_name, user=user, password=password, connect_timeout=8)
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            # Garante organização própria da instância MSI com chave de tutela
            cur.execute("SELECT id_org FROM organizacoes ORDER BY id_org ASC LIMIT 1")
            org_row = cur.fetchone()
            if org_row:
                id_org = org_row[0]
            else:
                key_hash = hashlib.sha256(agent_bootstrap_key.encode("utf-8")).hexdigest() if agent_bootstrap_key else None
                key_prefix = f"{agent_bootstrap_key[:10]}..." if agent_bootstrap_key else None
                cur.execute(
                    """
                    INSERT INTO organizacoes (nome, slug, enrollment_key_hash, enrollment_key_prefix, origem_instalacao, ativo, ultima_atividade)
                    VALUES (%s, %s, %s, %s, 'msi-setup', true, now())
                    RETURNING id_org
                    """,
                    (f"Instância {admin_nome.strip() or 'InsightUtil'}", f"instancia-{secrets.token_hex(4)}", key_hash, key_prefix),
                )
                id_org = cur.fetchone()[0]

            cur.execute("SELECT id_user FROM usuarios WHERE lower(email) = %s LIMIT 1", (email_norm,))
            row = cur.fetchone()
            pwd_hash = bcrypt.hashpw(admin_senha.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")
            if row:
                cur.execute(
                    """
                    UPDATE usuarios
                    SET nome = %s, senha_hash = %s, papel = 'admin', id_org = COALESCE(id_org, %s),
                        ativo = true, consentimento_lgpd = true, consentimento_lgpd_em = COALESCE(consentimento_lgpd_em, now()),
                        versao_termos = '1.0'
                    WHERE id_user = %s
                    """,
                    (admin_nome.strip() or "Administrador", pwd_hash, id_org, row[0]),
                )
                log_fn(f"Conta Admin '{email_norm}' atualizada e vinculada à organização #{id_org}.")
            else:
                cur.execute(
                    """
                    INSERT INTO usuarios (id_org, nome, email, senha_hash, papel, ativo, consentimento_lgpd, consentimento_lgpd_em, versao_termos)
                    VALUES (%s, %s, %s, %s, 'admin', true, true, now(), '1.0')
                    """,
                    (id_org, admin_nome.strip() or "Administrador", email_norm, pwd_hash),
                )
                log_fn(f"Conta Admin '{email_norm}' criada sob tutela da organização #{id_org}.")
    finally:
        conn.close()


class InsightUtilLauncherApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("InsightUtil — Painel da Instância")
        self.root.geometry("760x660")
        self.root.minsize(700, 600)
        self.root.configure(bg=BG_BODY)

        ico_path = get_app_base_dir() / "assets" / "insightutil.ico"
        if not ico_path.is_file():
            ico_path = get_app_base_dir() / "packaging" / "assets" / "insightutil.ico"
        if ico_path.is_file():
            try:
                self.root.iconbitmap(str(ico_path))
            except Exception:
                pass

        self.env_path = get_env_file_path()
        self.env_data = _read_env_dict(self.env_path)

        self.uvicorn_server = None
        self.server_thread: threading.Thread | None = None
        self.agent_stop_event = threading.Event()
        self.agent_thread: threading.Thread | None = None
        self.oracle_stop_event = threading.Event()
        self.oracle_thread: threading.Thread | None = None
        self.server_running = False

        self.container = tk.Frame(self.root, bg=BG_BODY)
        self.container.pack(fill="both", expand=True, padx=20, pady=18)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        if self._is_configured():
            self.show_control_panel(auto_start=True)
        else:
            self.show_setup_wizard()

    def _is_configured(self) -> bool:
        self.env_data = _read_env_dict(self.env_path)
        return bool(self.env_data.get("DATABASE_URL") and self.env_data.get("SECRET_KEY"))

    def _clear_container(self):
        for w in self.container.winfo_children():
            w.destroy()

    def _make_entry(self, parent, textvariable, show="", width=36):
        entry = tk.Entry(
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
        return entry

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
            padx=14,
            pady=7,
            cursor="hand2",
            font=("Consolas", 10, "bold"),
            highlightthickness=1,
            highlightbackground=LIME if primary else (DANGER if danger else BORDER),
        )

    # =========================================================================
    # TELA 1: ASSISTENTE DE CONFIGURAÇÃO INICIAL
    # =========================================================================
    def show_setup_wizard(self):
        self.stop_server()
        self._clear_container()

        pg = _parse_pg_url(self.env_data.get("DATABASE_URL", ""))
        self.var_pg_host = tk.StringVar(value=pg["host"])
        self.var_pg_port = tk.StringVar(value=pg["port"])
        self.var_pg_db = tk.StringVar(value=pg["db"])
        self.var_pg_user = tk.StringVar(value=pg["user"])
        self.var_pg_pass = tk.StringVar(value=pg["password"])

        self.var_app_port = tk.StringVar(value=self.env_data.get("APP_PORT", "8000"))
        self.var_secret = tk.StringVar(value=self.env_data.get("SECRET_KEY") or secrets.token_hex(32))
        self.var_agent_key = tk.StringVar(value=self.env_data.get("AGENT_BOOTSTRAP_KEY") or secrets.token_hex(24))
        self.var_admin_key = tk.StringVar(value=self.env_data.get("ADMIN_BOOTSTRAP_KEY") or secrets.token_hex(24))

        self.var_admin_nome = tk.StringVar(value="Administrador")
        self.var_admin_email = tk.StringVar(value="admin@insightutil.local")
        self.var_admin_senha = tk.StringVar(value="")

        # Cabeçalho
        tk.Label(
            self.container,
            text="// ASSISTENTE DE CONFIGURAÇÃO INICIAL",
            bg=BG_BODY,
            fg=LIME,
            font=("Consolas", 10, "bold"),
        ).pack(anchor="w")
        tk.Label(
            self.container,
            text="InsightUtil — Configurar Instância",
            bg=BG_BODY,
            fg=TEXT_PRIMARY,
            font=("Consolas", 18, "bold"),
        ).pack(anchor="w", pady=(2, 4))
        tk.Label(
            self.container,
            text=f"Arquivo de configuração: {self.env_path}",
            bg=BG_BODY,
            fg=TEXT_SECONDARY,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 12))

        # Card 1: PostgreSQL
        c1 = tk.Frame(self.container, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER, padx=14, pady=12)
        c1.pack(fill="x", pady=(0, 10))
        tk.Label(c1, text="1. BANCO DE DADOS POSTGRESQL (LOCAL OU REMOTO)", bg=BG_CARD, fg=LIME, font=("Consolas", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        fields_pg = [
            ("Host:", self.var_pg_host, "", 26),
            ("Porta:", self.var_pg_port, "", 10),
            ("Banco:", self.var_pg_db, "", 26),
            ("Usuário:", self.var_pg_user, "", 20),
            ("Senha:", self.var_pg_pass, "*", 26),
        ]
        for idx, (lbl, var, show, w) in enumerate(fields_pg):
            r = 1 + (idx // 2)
            col = (idx % 2) * 2
            tk.Label(c1, text=lbl, bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).grid(row=r, column=col, sticky="w", padx=(0, 6), pady=4)
            self._make_entry(c1, var, show=show, width=w).grid(row=r, column=col + 1, sticky="w", padx=(0, 14), pady=4)

        self._make_button(c1, "Testar Conexão PostgreSQL", self.testar_postgres).grid(row=3, column=2, columnspan=2, sticky="e", pady=4)

        # Card 2: Instância & Chaves
        c2 = tk.Frame(self.container, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER, padx=14, pady=12)
        c2.pack(fill="x", pady=(0, 10))
        tk.Label(c2, text="2. INSTÂNCIA E SEGURANÇA", bg=BG_CARD, fg=LIME, font=("Consolas", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        tk.Label(c2, text="Porta HTTP:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", padx=(0, 6), pady=4)
        self._make_entry(c2, self.var_app_port, width=10).grid(row=1, column=1, sticky="w", padx=(0, 14), pady=4)

        tk.Label(c2, text="Chave Bootstrap Agentes:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).grid(row=1, column=2, sticky="w", padx=(0, 6), pady=4)
        self._make_entry(c2, self.var_agent_key, width=32).grid(row=1, column=3, sticky="w", pady=4)

        # Card 3: Super-Admin inicial
        c3 = tk.Frame(self.container, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER, padx=14, pady=12)
        c3.pack(fill="x", pady=(0, 10))
        tk.Label(c3, text="3. CONTA SUPER-ADMIN INICIAL (OPCIONAL SE JÁ EXISTIR)", bg=BG_CARD, fg=LIME, font=("Consolas", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        tk.Label(c3, text="Nome:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", padx=(0, 6), pady=4)
        self._make_entry(c3, self.var_admin_nome, width=24).grid(row=1, column=1, sticky="w", padx=(0, 14), pady=4)
        tk.Label(c3, text="E-mail:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).grid(row=1, column=2, sticky="w", padx=(0, 6), pady=4)
        self._make_entry(c3, self.var_admin_email, width=28).grid(row=1, column=3, sticky="w", pady=4)
        tk.Label(c3, text="Senha (mín. 8):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", padx=(0, 6), pady=4)
        self._make_entry(c3, self.var_admin_senha, show="*", width=24).grid(row=2, column=1, sticky="w", padx=(0, 14), pady=4)

        # Log do assistente
        self.wizard_log = scrolledtext.ScrolledText(
            self.container,
            height=7,
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            font=("Consolas", 9),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        self.wizard_log.pack(fill="both", expand=True, pady=(0, 10))

        # Ações
        actions = tk.Frame(self.container, bg=BG_BODY)
        actions.pack(fill="x")
        self.btn_wizard_apply = self._make_button(
            actions,
            "Aplicar Migrations, Criar Admin e Iniciar Instância",
            self.aplicar_configuracao_inicial,
            primary=True,
        )
        self.btn_wizard_apply.pack(side="left")

        if self._is_configured():
            self._make_button(actions, "Voltar ao Painel", lambda: self.show_control_panel(auto_start=False)).pack(side="right")

    def _log_wizard(self, msg: str):
        def _append():
            if hasattr(self, "wizard_log") and self.wizard_log.winfo_exists():
                self.wizard_log.insert("end", f"{msg}\n")
                self.wizard_log.see("end")
        self.root.after(0, _append)

    def testar_postgres(self):
        host = self.var_pg_host.get().strip() or "localhost"
        port = self.var_pg_port.get().strip() or "5432"
        db = self.var_pg_db.get().strip() or "insightutil"
        user = self.var_pg_user.get().strip() or "postgres"
        pwd = self.var_pg_pass.get()
        try:
            conn = psycopg2.connect(host=host, port=int(port), dbname=db, user=user, password=pwd, connect_timeout=6)
            with conn.cursor() as cur:
                cur.execute("SELECT version()")
                ver = cur.fetchone()[0]
            conn.close()
            self._log_wizard(f"[OK] Conectado ao PostgreSQL: {ver[:70]}")
            messagebox.showinfo("PostgreSQL OK", f"Conexão estabelecida com sucesso!\n\n{ver[:90]}")
        except Exception as exc:
            self._log_wizard(f"[ERRO] Falha ao conectar no PostgreSQL: {exc}")
            messagebox.showerror("Erro de Conexão", f"Não foi possível conectar ao PostgreSQL:\n\n{exc}")

    def aplicar_configuracao_inicial(self):
        host = self.var_pg_host.get().strip() or "localhost"
        port = self.var_pg_port.get().strip() or "5432"
        db = self.var_pg_db.get().strip() or "insightutil"
        user = self.var_pg_user.get().strip() or "postgres"
        pwd = self.var_pg_pass.get()
        app_port = self.var_app_port.get().strip() or "8000"
        admin_senha = self.var_admin_senha.get()

        if admin_senha and len(admin_senha) < 8:
            messagebox.showwarning("Senha curta", "A senha do Super-Admin deve ter no mínimo 8 caracteres.")
            return

        self.btn_wizard_apply.configure(state="disabled")

        def _worker():
            try:
                async_url, sync_url = _build_pg_urls(host, port, db, user, pwd)
                lan_ip = _detect_lan_ip()
                origins = f"http://localhost:{app_port},http://127.0.0.1:{app_port},http://{lan_ip}:{app_port}"

                env_values = {
                    "ENV": "production",
                    "COOKIE_SECURE": "false",
                    "APP_PORT": app_port,
                    "DATABASE_URL": async_url,
                    "SECRET_KEY": self.var_secret.get().strip() or secrets.token_hex(32),
                    "ALGORITHM": "HS256",
                    "ACCESS_TOKEN_EXPIRE_MINUTES": "30",
                    "REFRESH_TOKEN_EXPIRE_HOURS": "8",
                    "AGENT_BOOTSTRAP_KEY": self.var_agent_key.get().strip() or secrets.token_hex(24),
                    "ADMIN_BOOTSTRAP_KEY": self.var_admin_key.get().strip() or secrets.token_hex(24),
                    "ALLOWED_ORIGINS": origins,
                    "ALLOWED_ORIGINS_PROD": origins,
                    "ALLOWED_ORIGINS_DEV": f"{origins},http://localhost:3000",
                    "API_BASE_URL": f"http://127.0.0.1:{app_port}/api/v1",
                }
                _write_env_dict(self.env_path, env_values)
                for k, v in env_values.items():
                    os.environ[k] = v
                self._log_wizard(f"[OK] Configuração salva em {self.env_path}")

                _run_migrations(sync_url, self._log_wizard)

                if admin_senha:
                    _ensure_super_admin(
                        host,
                        port,
                        db,
                        user,
                        pwd,
                        self.var_admin_nome.get(),
                        self.var_admin_email.get(),
                        admin_senha,
                        env_values["AGENT_BOOTSTRAP_KEY"],
                        self._log_wizard,
                    )

                self._log_wizard("[OK] Instância pronta! Abrindo painel de controle...")
                self.root.after(400, lambda: self.show_control_panel(auto_start=True))
            except Exception as exc:
                self._log_wizard(f"[ERRO] {exc}")
                self.root.after(0, lambda e=exc: messagebox.showerror("Falha na Configuração", str(e)))
            finally:
                self.root.after(
                    0,
                    lambda: self.btn_wizard_apply.configure(state="normal")
                    if hasattr(self, "btn_wizard_apply") and self.btn_wizard_apply.winfo_exists()
                    else None,
                )

        threading.Thread(target=_worker, daemon=True).start()

    # =========================================================================
    # TELA 2: PAINEL DE CONTROLE DA INSTÂNCIA
    # =========================================================================
    def show_control_panel(self, auto_start: bool = True):
        self._clear_container()
        load_app_env()
        self.env_data = _read_env_dict(self.env_path)
        for k, v in self.env_data.items():
            os.environ[k] = v

        port = int(self.env_data.get("APP_PORT", "8000") or "8000")
        lan_ip = _detect_lan_ip()
        self.local_url = f"http://localhost:{port}"
        self.lan_url = f"http://{lan_ip}:{port}"
        self.agent_bootstrap_key = self.env_data.get("AGENT_BOOTSTRAP_KEY", "")

        tk.Label(self.container, text="// SERVIDOR INSIGHTUTIL", bg=BG_BODY, fg=LIME, font=("Consolas", 10, "bold")).pack(anchor="w")
        tk.Label(self.container, text="InsightUtil_", bg=BG_BODY, fg=TEXT_PRIMARY, font=("Consolas", 20, "bold")).pack(anchor="w", pady=(2, 10))

        # Status Card
        card = tk.Frame(self.container, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER, padx=16, pady=14)
        card.pack(fill="x", pady=(0, 12))

        self.lbl_status = tk.Label(card, text="● Parado", bg=BG_CARD, fg=WARNING, font=("Consolas", 12, "bold"))
        self.lbl_status.pack(anchor="w", pady=(0, 8))

        info_grid = tk.Frame(card, bg=BG_CARD)
        info_grid.pack(fill="x")

        rows = [
            ("Painel Local:", self.local_url),
            ("URL na Rede (para agentes):", self.lan_url),
            ("Chave Bootstrap Agentes:", self.agent_bootstrap_key or "(não definida)"),
            ("Arquivo .env:", str(self.env_path)),
        ]
        for idx, (k, v) in enumerate(rows):
            tk.Label(info_grid, text=k, bg=BG_CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 9, "bold")).grid(row=idx, column=0, sticky="w", padx=(0, 10), pady=3)
            tk.Label(info_grid, text=v, bg=BG_CARD, fg=TEXT_PRIMARY, font=("Consolas", 9)).grid(row=idx, column=1, sticky="w", pady=3)

        # Opção agente local
        self.var_run_local_agent = tk.BooleanVar(value=True)
        chk = tk.Checkbutton(
            card,
            text="Monitorar este computador automaticamente (executar Agente local integrado)",
            variable=self.var_run_local_agent,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            selectcolor=BG_INPUT,
            activebackground=BG_CARD,
            activeforeground=LIME,
            font=("Segoe UI", 9),
            command=self._toggle_local_agent,
        )
        chk.pack(anchor="w", pady=(10, 0))

        # Botões principais
        btns = tk.Frame(self.container, bg=BG_BODY)
        btns.pack(fill="x", pady=(0, 10))

        self._make_button(btns, "Abrir Painel no Navegador", self.abrir_navegador, primary=True).pack(side="left", padx=(0, 8))
        self._make_button(btns, "Copiar Chave Agentes", self.copiar_chave_agentes).pack(side="left", padx=(0, 8))
        self._make_button(btns, "Reconfigurar Banco / Admin", self.show_setup_wizard).pack(side="left", padx=(0, 8))
        self.btn_toggle_server = self._make_button(btns, "Iniciar Servidor", self.toggle_server)
        self.btn_toggle_server.pack(side="right")

        # Console de Logs
        tk.Label(self.container, text="// LOG DA INSTÂNCIA", bg=BG_BODY, fg=LIME, font=("Consolas", 9, "bold")).pack(anchor="w", pady=(4, 4))
        self.panel_log = scrolledtext.ScrolledText(
            self.container,
            height=15,
            bg=BG_INPUT,
            fg=TEXT_SECONDARY,
            font=("Consolas", 9),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        self.panel_log.pack(fill="both", expand=True)

        if auto_start:
            self.start_server(open_browser=True)

    def _log_panel(self, msg: str):
        def _append():
            if hasattr(self, "panel_log") and self.panel_log.winfo_exists():
                self.panel_log.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n")
                self.panel_log.see("end")
        self.root.after(0, _append)

    def _set_status(self, text: str, color: str):
        def _upd():
            if hasattr(self, "lbl_status") and self.lbl_status.winfo_exists():
                self.lbl_status.configure(text=text, fg=color)
        self.root.after(0, _upd)

    def copiar_chave_agentes(self):
        if not self.agent_bootstrap_key:
            messagebox.showwarning("Sem chave", "Nenhuma AGENT_BOOTSTRAP_KEY configurada.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.agent_bootstrap_key)
        self._log_panel("AGENT_BOOTSTRAP_KEY copiada para a área de transferência.")

    def abrir_navegador(self):
        webbrowser.open(self.local_url)

    def toggle_server(self):
        if self.server_running:
            self.stop_server()
        else:
            self.start_server(open_browser=False)

    def start_server(self, open_browser: bool = False):
        if self.server_running:
            return
        port = int(self.env_data.get("APP_PORT", "8000") or "8000")
        self._set_status("● Iniciando servidor...", WARNING)
        self._log_panel(f"Iniciando servidor InsightUtil na porta {port}...")

        def _run_uvicorn():
            try:
                import uvicorn
                from app.main import app as fastapi_app

                config = uvicorn.Config(
                    fastapi_app,
                    host="0.0.0.0",
                    port=port,
                    log_level="info",
                    access_log=False,
                )
                self.uvicorn_server = uvicorn.Server(config)
                self.server_running = True
                self.root.after(
                    0,
                    lambda: self.btn_toggle_server.configure(text="Parar Servidor")
                    if hasattr(self, "btn_toggle_server") and self.btn_toggle_server.winfo_exists()
                    else None,
                )
                self.uvicorn_server.run()
            except Exception as exc:
                self._log_panel(f"[ERRO] Servidor interrompido: {exc}")
                self._set_status("● Erro ao iniciar", DANGER)
            finally:
                self.server_running = False
                self._set_status("● Parado", WARNING)
                self.root.after(
                    0,
                    lambda: self.btn_toggle_server.configure(text="Iniciar Servidor")
                    if hasattr(self, "btn_toggle_server") and self.btn_toggle_server.winfo_exists()
                    else None,
                )

        self.server_thread = threading.Thread(target=_run_uvicorn, daemon=True)
        self.server_thread.start()

        def _wait_ready():
            for _ in range(40):
                try:
                    with urllib.request.urlopen(f"{self.local_url}/api/v1/health", timeout=1.5) as resp:
                        if resp.status == 200:
                            self._set_status(f"● Online ({self.local_url})", LIME)
                            self._log_panel(f"Instância online! Painel acessível em {self.local_url} e {self.lan_url}")
                            if open_browser:
                                webbrowser.open(self.local_url)
                            if self.var_run_local_agent.get():
                                self._start_local_agent()
                            self._start_oracle_heartbeat()
                            return
                except Exception:
                    time.sleep(0.5)
            self._log_panel("Aguardando inicialização do banco/API...")

        threading.Thread(target=_wait_ready, daemon=True).start()

    def stop_server(self):
        self._stop_local_agent()
        self.oracle_stop_event.set()
        if self.uvicorn_server is not None:
            self.uvicorn_server.should_exit = True
            self.uvicorn_server = None
        self.server_running = False
        self._log_panel("Servidor encerrado.")

    def _start_oracle_heartbeat(self):
        """
        Envia heartbeat leve (opcional) para a instância central Oráculo quando
        CENTRAL_ORACLE_URL estiver definido (via default_config.json ou .env).
        Interrompe silenciosamente se o Oráculo retornar 404 (modo Oráculo desativado).
        """
        defaults = _read_default_config()
        central_url = (
            self.env_data.get("CENTRAL_ORACLE_URL")
            or defaults.get("central_oracle_url")
            or defaults.get("server_url")
            or ""
        ).strip().rstrip("/")
        if not central_url or not central_url.startswith(("http://", "https://")):
            return
        if self.oracle_thread and self.oracle_thread.is_alive():
            return

        instance_id = self.env_data.get("INSTANCE_ID", "").strip()
        if not instance_id:
            instance_id = f"{socket.gethostname().lower()}-{secrets.token_hex(4)}"
            self.env_data["INSTANCE_ID"] = instance_id
            try:
                _write_env_dict(self.env_path, self.env_data)
            except Exception:
                pass

        self.oracle_stop_event.clear()
        endpoint = f"{central_url}/api/v1/oraculo/registrar-instancia"

        def _heartbeat_loop():
            while not self.oracle_stop_event.is_set() and self.server_running:
                try:
                    total_hosts = 0
                    hosts_online = 0
                    resp_nome = None
                    resp_email = None
                    db_url = self.env_data.get("DATABASE_URL", "")
                    if db_url:
                        pg = _parse_pg_url(db_url)
                        try:
                            conn = psycopg2.connect(
                                host=pg["host"],
                                port=int(pg["port"]),
                                dbname=pg["db"],
                                user=pg["user"],
                                password=pg["password"],
                                connect_timeout=3,
                            )
                            with conn, conn.cursor() as cur:
                                cur.execute("SELECT COUNT(*) FROM hosts")
                                total_hosts = int(cur.fetchone()[0] or 0)
                                cur.execute(
                                    "SELECT COUNT(DISTINCT id_host) FROM metricas "
                                    "WHERE data_coleta >= (now() - INTERVAL '60 seconds')"
                                )
                                hosts_online = int(cur.fetchone()[0] or 0)
                                cur.execute(
                                    "SELECT nome, email FROM usuarios "
                                    "WHERE papel IN ('admin', 'oraculo') ORDER BY id_user ASC LIMIT 1"
                                )
                                urow = cur.fetchone()
                                if urow:
                                    resp_nome, resp_email = urow[0], urow[1]
                            conn.close()
                        except Exception:
                            pass

                    body = json.dumps({
                        "instance_id": instance_id,
                        "nome_instancia": f"Instância {socket.gethostname()}",
                        "responsavel_nome": resp_nome,
                        "responsavel_email": resp_email,
                        "versao_app": "1.0.0",
                        "total_hosts": total_hosts,
                        "hosts_online": hosts_online,
                        "origem_instalacao": "msi-setup-remoto",
                    }).encode("utf-8")

                    headers = {"Content-Type": "application/json"}
                    oracle_key = (self.env_data.get("ORACLE_INGEST_KEY") or defaults.get("oracle_ingest_key") or "").strip()
                    if oracle_key:
                        headers["X-Oracle-Key"] = oracle_key

                    req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
                    ctx = ssl.create_default_context(cafile=certifi.where()) if endpoint.startswith("https://") else None
                    with urllib.request.urlopen(req, timeout=20, context=ctx):
                        pass
                except urllib.error.HTTPError as http_err:
                    if http_err.code == 404:
                        # Modo Oráculo foi desativado no servidor central — encerra silenciosamente
                        return
                except Exception:
                    pass

                self.oracle_stop_event.wait(60)

        self.oracle_thread = threading.Thread(target=_heartbeat_loop, daemon=True)
        self.oracle_thread.start()

    def _toggle_local_agent(self):
        if self.var_run_local_agent.get() and self.server_running:
            self._start_local_agent()
        else:
            self._stop_local_agent()

    def _start_local_agent(self):
        if self.agent_thread and self.agent_thread.is_alive():
            return
        self.agent_stop_event.clear()

        def _agent_worker():
            try:
                agent_path = get_app_base_dir() / "app" / "services" / "agenteV0.2.py"
                if agent_path.is_file():
                    spec = importlib.util.spec_from_file_location("insightutil_agente_local", str(agent_path))
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                else:
                    mod = importlib.import_module("app.services.agenteV0.2")

                mod.recarregar_configuracoes(
                    api_base_url=f"{self.local_url}/api/v1",
                    bootstrap_key=self.agent_bootstrap_key,
                )
                self._log_panel("Iniciando agente local de telemetria...")
                host_id = mod.auto_registrar()
                self._log_panel(f"Agente local conectado (Host #{host_id}).")
                mod.coletar_e_enviar(host_id, stop_event=self.agent_stop_event)
            except Exception as exc:
                self._log_panel(f"[Agente local] {exc}")

        self.agent_thread = threading.Thread(target=_agent_worker, daemon=True)
        self.agent_thread.start()

    def _stop_local_agent(self):
        self.agent_stop_event.set()

    def on_close(self):
        self.stop_server()
        self.root.destroy()


_SERVER_MUTEX = None


def _acquire_server_single_instance() -> bool:
    global _SERVER_MUTEX
    if os.name != "nt":
        return True
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, "Local\\InsightUtilServer_SingleInstance_v1")
        if handle and kernel32.GetLastError() == 183:
            kernel32.CloseHandle(handle)
            return False
        _SERVER_MUTEX = handle
    except Exception:
        pass
    return True


def main():
    multiprocessing.freeze_support()
    if not _acquire_server_single_instance():
        sys.exit(0)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    root = tk.Tk()
    InsightUtilLauncherApp(root)
    root.mainloop()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
