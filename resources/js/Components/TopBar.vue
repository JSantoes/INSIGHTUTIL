<template>
  <header class="top-bar">
    <div class="top-bar-content">
      <div class="top-bar-left">
        <div class="window-dots" aria-hidden="true">
          <span class="window-dot close"></span>
          <span class="window-dot minimize"></span>
          <span class="window-dot maximize"></span>
        </div>

        <div class="logo">
          <span class="logo-text">InsightUtil</span><span class="cursor-blink">_</span>
        </div>

        <div class="topbar-meta">
          <span class="meta-sep">|</span>
          <span class="status-indicator">
            <span class="status-dot-glow"></span>
            <span class="status-text">Sistema Online</span>
          </span>
          <template v-if="userName || userPapel">
            <span class="meta-sep">|</span>
            <span class="meta-user">{{ userName }}</span>
            <span v-if="userPapel" class="meta-role">[{{ userPapel }}]</span>
          </template>
        </div>
      </div>

      <div class="top-bar-right">
        <!-- Botão de Notificações + Dropdown -->
        <div ref="notifContainer" class="notifications-wrapper">
          <button
            class="icon-button"
            :class="{ active: dropdownOpen }"
            @click="toggleNotifications"
            title="Notificações e Alertas"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
              <path d="M13.73 21a2 2 0 0 1-3.46 0" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            <span v-if="badgeCount > 0" class="notification-badge">{{ badgeCount }}</span>
          </button>

          <div v-if="dropdownOpen" class="notif-dropdown">
            <div class="notif-header">
              <div>
                <span class="notif-eyebrow">// NOTIFICAÇÕES</span>
                <div class="notif-counters">
                  <span class="badge crit">{{ resumo.criticos }} críticos</span>
                  <span class="badge high">{{ resumo.avisos }} avisos</span>
                </div>
              </div>
              <button
                v-if="resumo.nao_lidos > 0"
                type="button"
                class="btn btn-secondary btn-sm"
                @click="marcarTodosLidos"
              >
                Marcar lidos
              </button>
            </div>

            <div class="notif-body">
              <div v-if="!notificationsEnabled" class="notif-paused-banner">
                Notificações pausadas em Configurações.
              </div>
              <div v-if="loadingNotif" class="notif-empty">
                Carregando alertas...
              </div>
              <div v-else-if="resumo.recentes.length === 0" class="notif-empty">
                Nenhum alerta ativo no momento.
              </div>
              <button
                v-else
                v-for="alerta in resumo.recentes"
                :key="alerta.id_alerta"
                type="button"
                :class="['notif-item', alerta.nivel, { unread: !alerta.lido }]"
                @click="abrirAlerta(alerta)"
              >
                <div class="notif-item-top">
                  <span :class="['notif-lvl', alerta.nivel]">
                    [{{ nivelLabel(alerta.nivel) }}] {{ alerta.host_nome }}
                  </span>
                  <span class="notif-time">{{ formatRelativeTime(alerta.criado_em) }}</span>
                </div>
                <p class="notif-desc">{{ alerta.descricao }}</p>
                <div class="notif-item-foot">
                  <span class="notif-ip">{{ alerta.host_ip }}</span>
                  <span v-if="alerta.setor_nome" class="notif-setor">{{ alerta.setor_nome }}</span>
                  <span v-if="!alerta.lido" class="unread-dot" title="Não lido"></span>
                </div>
              </button>
            </div>

            <div class="notif-footer">
              <button type="button" class="btn btn-primary btn-sm full-btn" @click="verTodosAlertas">
                Ver todos os alertas ({{ resumo.total_ativos }})
              </button>
            </div>
          </div>
        </div>

        <div class="user-menu">
          <div class="chip-group">
            <span class="chip active user-chip" :title="userName">
              {{ userInitials }}
            </span>
          </div>
          <button class="btn btn-primary logout-button" @click="handleLogout">
            Sair
          </button>
        </div>
      </div>
    </div>
  </header>
</template>

<script>
import auth from '../Utils/auth';
import SystemController from '../Utils/SystemController';
import { getSettings, onSettingsChanged } from '../Utils/settingsStore';

export default {
  name: 'TopBar',
  props: {
    alertsVersion: {
      type: Number,
      default: 0
    }
  },
  data() {
    const cfg = getSettings();
    return {
      controller: new SystemController(),
      userName: auth.getUserNome() || 'Usuário',
      userPapel: auth.getUserPapel() || '',
      dropdownOpen: false,
      loadingNotif: false,
      markingRead: false,
      notificationsEnabled: cfg.notifications,
      unsubscribeSettings: null,
      pollTimer: null,
      resumo: {
        total_ativos: 0,
        criticos: 0,
        avisos: 0,
        info: 0,
        nao_lidos: 0,
        recentes: []
      }
    };
  },
  computed: {
    badgeCount() {
      if (!this.notificationsEnabled) return 0;
      return Number(this.resumo.nao_lidos) || 0;
    },
    userInitials() {
      const parts = (this.userName || 'U').trim().split(/\s+/);
      if (parts.length >= 2) {
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
      }
      return (this.userName || 'U').slice(0, 2).toUpperCase();
    }
  },
  watch: {
    alertsVersion() {
      this.carregarResumoAlertas();
    }
  },
  mounted() {
    this.carregarResumoAlertas();
    this.iniciarPolling();
    this.unsubscribeSettings = onSettingsChanged((cfg) => {
      this.notificationsEnabled = Boolean(cfg.notifications);
      if (this.notificationsEnabled) {
        this.carregarResumoAlertas();
        this.iniciarPolling();
      } else {
        this.pararPolling();
      }
    });
    document.addEventListener('click', this.handleClickOutside);
  },
  beforeUnmount() {
    this.pararPolling();
    if (this.unsubscribeSettings) this.unsubscribeSettings();
    document.removeEventListener('click', this.handleClickOutside);
  },
  methods: {
    iniciarPolling() {
      this.pararPolling();
      if (!this.notificationsEnabled) return;
      this.pollTimer = setInterval(() => {
        this.carregarResumoAlertas();
      }, 10000);
    },
    pararPolling() {
      if (this.pollTimer) {
        clearInterval(this.pollTimer);
        this.pollTimer = null;
      }
    },
    async carregarResumoAlertas() {
      try {
        const dados = await this.controller.getAlertasResumo();
        if (dados) {
          this.resumo = dados;
        }
      } catch (err) {
        console.error('Erro ao carregar notificações:', err);
      }
    },
    async toggleNotifications() {
      this.dropdownOpen = !this.dropdownOpen;
      if (this.dropdownOpen) {
        this.loadingNotif = true;
        await this.carregarResumoAlertas();
        this.loadingNotif = false;
      }
    },
    handleClickOutside(event) {
      const container = this.$refs.notifContainer;
      if (this.dropdownOpen && container && !container.contains(event.target)) {
        this.dropdownOpen = false;
      }
    },
    async abrirAlerta(alerta) {
      this.dropdownOpen = false;
      if (!alerta.lido) {
        alerta.lido = true;
        this.resumo.nao_lidos = Math.max((this.resumo.nao_lidos || 0) - 1, 0);
        try {
          await this.controller.marcarAlertaLido(alerta.id_alerta);
        } catch (_) {}
      }
      this.$emit('open-alert', alerta.id_alerta);
    },
    verTodosAlertas() {
      this.dropdownOpen = false;
      this.$emit('open-all-alerts');
    },
    async marcarTodosLidos() {
      if (this.markingRead) return;
      this.markingRead = true;
      try {
        await this.controller.marcarTodosAlertasLidos();
        this.resumo = {
          ...this.resumo,
          nao_lidos: 0,
          recentes: (this.resumo.recentes || []).map(a => ({ ...a, lido: true }))
        };
        await this.carregarResumoAlertas();
        this.$emit('alerts-updated');
      } catch (err) {
        console.error('Erro ao marcar alertas como lidos:', err);
      } finally {
        this.markingRead = false;
      }
    },
    nivelLabel(nivel) {
      if (nivel === 'critico') return 'CRÍTICO';
      if (nivel === 'aviso') return 'AVISO';
      return 'INFO';
    },
    formatRelativeTime(iso) {
      if (!iso) return '';
      const diffSec = Math.max(Math.floor((Date.now() - new Date(iso).getTime()) / 1000), 0);
      if (diffSec < 60) return `há ${diffSec}s`;
      const min = Math.floor(diffSec / 60);
      if (min < 60) return `há ${min}min`;
      const hr = Math.floor(min / 60);
      if (hr < 24) return `há ${hr}h`;
      return `há ${Math.floor(hr / 24)}d`;
    },
    async handleLogout() {
      await auth.logout();
      this.$router.push('/login');
    }
  }
};
</script>

<style scoped>
.top-bar {
  background-color: var(--bg-topbar);
  border-bottom: 1px solid var(--border-subtle);
  height: var(--topbar-height);
  position: sticky;
  top: 0;
  z-index: 50;
}

.top-bar-content {
  max-width: var(--container-max-w);
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
  padding: 0 var(--space-28);
}

.top-bar-left {
  display: flex;
  align-items: center;
  gap: var(--space-14);
}

.logo {
  display: inline-flex;
  align-items: center;
  font-family: var(--font-mono);
  font-size: var(--fs-brand);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.logo-text {
  color: var(--text-primary);
}

.topbar-meta {
  display: inline-flex;
  align-items: center;
  gap: var(--space-10);
  font-family: var(--font-mono);
  font-size: var(--fs-topbar-meta);
  font-weight: var(--fw-regular);
  color: var(--text-muted);
}

.meta-sep {
  color: var(--border-card);
}

.status-indicator {
  display: inline-flex;
  align-items: center;
  gap: var(--space-6);
}

.status-text {
  color: var(--text-secondary);
}

.meta-user {
  color: var(--text-secondary);
}

.meta-role {
  color: var(--lime-400);
  text-transform: uppercase;
}

.top-bar-right {
  display: flex;
  align-items: center;
  gap: var(--space-12);
}

.notifications-wrapper {
  position: relative;
}

.icon-button {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-card);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  cursor: pointer;
  padding: var(--space-6) var(--space-8);
  border-radius: var(--radius-control);
  transition: color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast);
}

.icon-button:hover,
.icon-button.active {
  background-color: var(--bg-card-hover);
  border-color: var(--lime-border);
  color: var(--text-primary);
}

.notification-badge {
  font-family: var(--font-mono);
  font-size: var(--fs-badge);
  font-weight: var(--fw-bold);
  background-color: var(--crit-bg);
  border: 1px solid var(--crit-border);
  color: var(--crit-text);
  border-radius: var(--radius-chip);
  padding: 0 var(--space-4);
  margin-left: var(--space-6);
  line-height: 1.4;
}

.notif-dropdown {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  width: 390px;
  max-width: calc(100vw - 24px);
  background-color: var(--bg-window);
  border: 1px solid var(--border-card-hover);
  border-radius: var(--radius-card);
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.65);
  z-index: 120;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.notif-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-10);
  padding: var(--space-12) var(--space-14);
  background-color: var(--bg-topbar);
  border-bottom: 1px solid var(--border-subtle);
}

.notif-eyebrow {
  display: block;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-wide);
  margin-bottom: var(--space-6);
}

.notif-counters {
  display: flex;
  gap: var(--space-6);
  flex-wrap: wrap;
}

.notif-body {
  max-height: 340px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.notif-empty {
  padding: var(--space-24) var(--space-16);
  text-align: center;
  color: var(--text-secondary);
  font-size: var(--fs-kpi-sub);
}

.notif-paused-banner {
  padding: var(--space-8) var(--space-14);
  background-color: var(--high-bg);
  border-bottom: 1px solid var(--high-border);
  color: var(--high-text);
  font-family: var(--font-mono);
  font-size: 11px;
  text-align: center;
}

.notif-item {
  width: 100%;
  text-align: left;
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--border-subtle);
  padding: var(--space-12) var(--space-14);
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  transition: background-color var(--transition-fast);
}

.notif-item:hover {
  background-color: var(--bg-card-hover);
}

.notif-item.unread {
  background-color: rgba(132, 204, 22, 0.05);
}

.notif-item-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-8);
}

.notif-lvl {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: var(--fw-bold);
}

.notif-lvl.critico { color: var(--crit-text); }
.notif-lvl.aviso { color: var(--high-text); }
.notif-lvl.info { color: var(--med-text); }

.notif-time {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-muted);
}

.notif-desc {
  font-size: 13px;
  color: var(--text-description);
  line-height: 1.4;
}

.notif-item-foot {
  display: flex;
  align-items: center;
  gap: var(--space-8);
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-muted);
}

.notif-setor {
  padding: 1px 6px;
  border-radius: var(--radius-chip);
  background-color: var(--bg-chip);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
}

.unread-dot {
  margin-left: auto;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background-color: var(--lime-400);
  box-shadow: var(--shadow-status-dot);
}

.notif-footer {
  padding: var(--space-10) var(--space-14);
  background-color: var(--bg-topbar);
  border-top: 1px solid var(--border-subtle);
}

.full-btn {
  width: 100%;
}

.user-menu {
  display: flex;
  align-items: center;
  gap: var(--space-10);
}

.user-chip {
  cursor: default;
}

.logout-button {
  padding: var(--space-6) var(--space-14);
}

@media (max-width: 540px) {
  .top-bar-content {
    padding: 0 var(--space-16);
  }

  .topbar-meta {
    display: none;
  }
}
</style>
