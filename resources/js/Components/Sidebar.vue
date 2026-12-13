<template>
  <aside class="sidebar">
    <nav class="sidebar-nav">
      <button 
        v-for="item in menuItems" 
        :key="item.id"
        :class="['sidebar-item', { active: activeSection === item.id }]"
        @click="changeSection(item.id)"
      >
        <span class="sidebar-item-left">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path :d="item.icon" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          <span>{{ item.label }}</span>
        </span>
        <span class="sidebar-arrow">&gt;</span>
      </button>
    </nav>

    <div class="sidebar-divider"></div>

    <div class="sidebar-metadata">
      <div class="meta-row">
        <span class="meta-key">Sistema:</span>
        <span class="meta-val">Online</span>
      </div>
      <div class="meta-row">
        <span class="meta-key">Agente:</span>
        <span class="meta-val">v0.2</span>
      </div>
      <div class="meta-row">
        <span class="meta-key">Polling:</span>
        <span class="meta-val">{{ pollingLabel }}</span>
      </div>
      <div v-if="userPapel" class="meta-row">
        <span class="meta-key">Perfil:</span>
        <span class="meta-val">{{ userPapel }}</span>
      </div>
    </div>
  </aside>
</template>

<script>
import auth from '../Utils/auth';
import SystemController from '../Utils/SystemController';
import { getSettings, onSettingsChanged } from '../Utils/settingsStore';

export default {
  name: 'Sidebar',
  props: {
    activeSection: {
      type: String,
      default: 'monitoring'
    }
  },
  data() {
    const cfg = getSettings();
    return {
      userPapel: auth.getUserPapel() || 'operador',
      oracleEnabled: false,
      autoUpdate: cfg.autoUpdate,
      refreshInterval: cfg.refreshInterval,
      unsubscribeSettings: null,
      baseMenuItems: [
        {
          id: 'monitoring',
          label: 'Monitoramento',
          icon: 'M9 19v-6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2zm0 0V9a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v10m-6 0a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2m0 0V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-2a2 2 0 0 1-2-2z'
        },
        {
          id: 'topology',
          label: 'Mapa de Fluxo',
          icon: 'M12 3a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM5 16a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zm14 0a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM10.5 7.5L6.5 16m7-8.5l4 8.5M7.5 18.5h9'
        },
        {
          id: 'reports',
          label: 'Relatórios',
          icon: 'M9 12h6m-6 4h6m2 5H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5.586a1 1 0 0 1 .707.293l5.414 5.414a1 1 0 0 1 .293.707V19a2 2 0 0 1-2 2z'
        },
        {
          id: 'alerts',
          label: 'Alertas',
          icon: 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z'
        },
        {
          id: 'settings',
          label: 'Configurações',
          icon: 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 0 0 2.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 0 0 1.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 0 0-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 0 0-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 0 0-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 0 0-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 0 0 1.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0z'
        }
      ]
    }
  },
  computed: {
    menuItems() {
      const items = [...this.baseMenuItems];
      if (this.oracleEnabled) {
        items.push({
          id: 'oracle',
          label: 'Oráculo (Global)',
          icon: 'M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5zM12 15a3 3 0 1 1 0-6 3 3 0 0 1 0 6z'
        });
      }
      return items;
    },
    pollingLabel() {
      if (!this.autoUpdate) return 'Manual';
      return `${(Number(this.refreshInterval || 4000) / 1000).toFixed(1)}s`;
    }
  },
  async mounted() {
    this.unsubscribeSettings = onSettingsChanged((cfg) => {
      this.autoUpdate = cfg.autoUpdate;
      this.refreshInterval = cfg.refreshInterval;
    });
    if ((this.userPapel || '').toLowerCase() === 'oraculo') {
      const ctrl = new SystemController();
      const st = await ctrl.getOraculoStatus();
      this.oracleEnabled = Boolean(st?.modulo_ativo && st?.usuario_oraculo);
    }
  },
  beforeUnmount() {
    if (this.unsubscribeSettings) this.unsubscribeSettings();
  },
  methods: {
    changeSection(section) {
      this.$emit('section-change', section);
    }
  }
}
</script>

<style scoped>
.sidebar {
  width: 100%;
  display: flex;
  flex-direction: column;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.sidebar-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-8);
  padding: var(--space-10) var(--space-14);
  border-radius: var(--radius-control);
  background: transparent;
  border: 1px solid transparent;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: var(--fs-nav);
  font-weight: var(--fw-semibold);
  cursor: pointer;
  transition: color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast);
  text-align: left;
  width: 100%;
}

.sidebar-item-left {
  display: inline-flex;
  align-items: center;
  gap: var(--space-10);
}

.sidebar-item:hover {
  background-color: var(--bg-nav-hover);
  color: var(--text-primary);
}

.sidebar-item.active {
  background-color: var(--lime-bg);
  border-color: var(--lime-border);
  color: var(--lime-400);
}

.sidebar-item svg {
  flex-shrink: 0;
}

.sidebar-arrow {
  font-family: var(--font-mono);
  font-size: var(--fs-nav);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  opacity: 0;
  transition: opacity var(--transition-fast);
}

.sidebar-item.active .sidebar-arrow {
  opacity: 1;
}

.sidebar-divider {
  height: 1px;
  background-color: var(--border-subtle);
  margin: var(--space-16) 0;
}

.sidebar-metadata {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  padding: 0 var(--space-6);
  font-family: var(--font-mono);
  font-size: var(--fs-sidebar-meta);
  font-weight: var(--fw-regular);
}

.meta-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-8);
}

.meta-key {
  color: var(--text-muted);
}

.meta-val {
  color: var(--text-secondary);
}

.meta-val.critical {
  color: var(--crit-text);
  font-weight: var(--fw-bold);
}

@media (max-width: 920px) {
  .sidebar-nav {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: var(--space-8);
  }

  .sidebar-metadata {
    flex-direction: row;
    flex-wrap: wrap;
    gap: var(--space-16);
  }
}

@media (max-width: 540px) {
  .sidebar-nav {
    grid-template-columns: 1fr;
  }
}
</style>
