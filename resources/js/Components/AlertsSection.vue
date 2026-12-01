<template>
  <div class="alerts-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// MONITORAMENTO DE EVENTOS</span>
        <h2 class="section-title">Alertas</h2>
        <p class="section-description">Gerencie e monitore os alertas do sistema.</p>
      </div>
      
      <div class="alert-stats">
        <span class="badge critical">{{ criticalCount }} Críticos</span>
        <span class="badge warning">{{ warningCount }} Avisos</span>
      </div>
    </div>

    <div class="alerts-panel panel">
      <div class="alerts-panel-header">
        <div class="alerts-panel-title-wrap">
          <span class="status-dot-glow"></span>
          <span class="alerts-panel-title">AVISOS • {{ alerts.length }} RECOMENDAÇÕES</span>
        </div>
      </div>

      <div class="alerts-list">
        <div v-for="alert in alerts" :key="alert.id" :class="['alert-item', alert.severity]">
          <div class="alert-content">
            <div class="alert-meta-row">
              <span class="alert-severity-tag">
                [{{ alert.severity === 'critical' ? 'CRÍTICO' : 'ALTO' }}] Telemetria
              </span>
              <span class="alert-time">{{ alert.time }}</span>
            </div>
            <h3 class="alert-title">{{ alert.title }}</h3>
            <p class="alert-description">{{ alert.description }}</p>
          </div>
          
          <button class="alert-dismiss" @click="dismissAlert(alert.id)" title="Dispensar alerta">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AlertsSection',
  data() {
    return {
      alerts: [
        {
          id: 1,
          title: 'CPU em alta utilização',
          description: 'O uso de CPU ultrapassou 85% no último minuto.',
          severity: 'critical',
          time: '2 min atrás'
        },
        {
          id: 2,
          title: 'Espaço em disco baixo',
          description: 'O disco C: tem menos de 10% de espaço livre.',
          severity: 'warning',
          time: '15 min atrás'
        },
        {
          id: 3,
          title: 'Memória RAM alta',
          description: 'Uso de memória RAM está em 78%.',
          severity: 'warning',
          time: '1 hora atrás'
        }
      ]
    }
  },
  computed: {
    criticalCount() {
      return this.alerts.filter(a => a.severity === 'critical').length;
    },
    warningCount() {
      return this.alerts.filter(a => a.severity === 'warning').length;
    }
  },
  methods: {
    dismissAlert(id) {
      this.alerts = this.alerts.filter(a => a.id !== id);
    }
  }
}
</script>

<style scoped>
.alerts-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-24);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-16);
  flex-wrap: wrap;
}

.section-title {
  margin-bottom: var(--space-4);
}

.alert-stats {
  display: flex;
  gap: var(--space-8);
}

.alerts-panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-16);
}

.alerts-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: var(--space-12);
  border-bottom: 1px solid var(--border-subtle);
}

.alerts-panel-title-wrap {
  display: inline-flex;
  align-items: center;
  gap: var(--space-8);
}

.alerts-panel-title {
  font-family: var(--font-mono);
  font-size: var(--fs-section-head);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-wide);
  text-transform: uppercase;
}

.alerts-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-12);
}

.alert-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-16);
  padding: var(--space-16) var(--space-20);
  border-radius: var(--radius-control);
  border: 1px solid var(--border-card);
  background-color: var(--bg-card);
}

.alert-item.critical {
  background-color: var(--crit-bg);
  border-color: var(--crit-border);
}

.alert-item.warning {
  background-color: var(--high-bg);
  border-color: var(--high-border);
}

.alert-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.alert-meta-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
}

.alert-severity-tag {
  font-family: var(--font-mono);
  font-size: var(--fs-severity-tag);
  font-weight: var(--fw-bold);
}

.alert-item.critical .alert-severity-tag {
  color: var(--crit-text);
}

.alert-item.warning .alert-severity-tag {
  color: var(--high-text);
}

.alert-time {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.alert-title {
  font-family: var(--font-sans);
  font-size: var(--fs-card-title);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.alert-description {
  font-family: var(--font-sans);
  font-size: var(--fs-body);
  font-weight: var(--fw-regular);
  color: var(--text-description);
}

.alert-dismiss {
  background: transparent;
  border: 1px solid transparent;
  color: var(--text-secondary);
  cursor: pointer;
  padding: var(--space-6);
  border-radius: var(--radius-control);
  transition: color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast);
}

.alert-dismiss:hover {
  background-color: var(--bg-nav-hover);
  border-color: var(--border-subtle);
  color: var(--text-primary);
}
</style>
