<template>
  <div class="alerts-section">
    <div class="section-header">
      <div>
        <h2 class="section-title">Alertas</h2>
        <p class="section-description">Gerencie e monitore os alertas do sistema.</p>
      </div>
      
      <div class="alert-stats">
        <span class="stat-item danger">{{ criticalCount }} Críticos</span>
        <span class="stat-item warning">{{ warningCount }} Avisos</span>
      </div>
    </div>

    <div class="alerts-list">
      <div v-for="alert in alerts" :key="alert.id" :class="['alert-item card', alert.severity]">
        <div class="alert-icon">
          <svg v-if="alert.severity === 'critical'" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
            <path d="M12 8v4M12 16h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
          <svg v-else width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        
        <div class="alert-content">
          <div class="alert-header">
            <h3 class="alert-title">{{ alert.title }}</h3>
            <span class="alert-time">{{ alert.time }}</span>
          </div>
          <p class="alert-description">{{ alert.description }}</p>
        </div>
        
        <button class="alert-dismiss" @click="dismissAlert(alert.id)">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M18 6L6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </button>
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
  animation: fadeIn 0.3s ease-in-out;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 2rem;
}

.section-title {
  font-size: 2rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
}

.section-description {
  color: var(--color-text-secondary);
}

.alert-stats {
  display: flex;
  gap: 1rem;
}

.stat-item {
  padding: 0.5rem 1rem;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  font-weight: 600;
}

.stat-item.danger {
  background-color: rgba(239, 68, 68, 0.1);
  color: var(--color-danger);
}

.stat-item.warning {
  background-color: rgba(245, 158, 11, 0.1);
  color: var(--color-warning);
}

.alerts-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.alert-item {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
  padding: 1.25rem;
  position: relative;
}

.alert-item.critical {
  border-left: 4px solid var(--color-danger);
}

.alert-item.warning {
  border-left: 4px solid var(--color-warning);
}

.alert-icon {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.alert-item.critical .alert-icon {
  background-color: rgba(239, 68, 68, 0.1);
  color: var(--color-danger);
}

.alert-item.warning .alert-icon {
  background-color: rgba(245, 158, 11, 0.1);
  color: var(--color-warning);
}

.alert-content {
  flex: 1;
}

.alert-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.alert-title {
  font-size: 1rem;
  font-weight: 600;
}

.alert-time {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.alert-description {
  color: var(--color-text-secondary);
  font-size: 0.9375rem;
}

.alert-dismiss {
  background: transparent;
  border: none;
  color: var(--color-text-secondary);
  cursor: pointer;
  padding: 0.5rem;
  border-radius: 0.375rem;
  transition: all 0.2s ease;
}

.alert-dismiss:hover {
  background-color: var(--color-bg-hover);
  color: var(--color-text-primary);
}
</style>
