<template>
  <div class="monitoring-section">
    <div class="section-header">
      <div>
        <h2 class="section-title">Monitoramento em Tempo Real</h2>
        <p class="section-description">Acompanhe o desempenho do sistema em tempo real.</p>
      </div>
      
      <div class="section-actions">
        <button 
          :class="['btn', autoRefresh ? 'btn-primary' : 'btn-secondary']"
          @click="toggleAutoRefresh"
        >
          <svg :class="['icon', { spin: autoRefresh }]" width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M1 4v6h6M23 20v-6h-6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          {{ autoRefresh ? 'Auto Refresh' : 'Manual' }}
        </button>
      </div>
    </div>

    <!-- Métricas gerais -->
    <div class="metrics-grid">
      <MetricCard 
        title="CPU"
        :value="systemData.cpu.percent_total"
        unit="%"
        :trend="5.2"
        icon="cpu"
      />
      
      <MetricCard 
        title="Memória RAM"
        :value="systemData.memory.percent"
        unit="%"
        :trend="-2.1"
        icon="memory"
      />
      
      <MetricCard 
        title="Processos"
        :value="systemData.processCount"
        unit=""
        :trend="3.8"
        icon="process"
      />
      
      <MetricCard 
        title="Rede - Enviado"
        :value="systemData.network.bytes_sent_gb"
        unit="GB"
        :trend="12.5"
        icon="network"
      />
    </div>

    <!-- Detalhes de CPU -->
    <div class="detail-section">
      <h3 class="detail-title">Detalhes de CPU</h3>
      <div class="cpu-cores">
        <div v-for="(core, index) in systemData.cpu.percent_per_core" :key="index" class="core-item">
          <div class="core-header">
            <span class="core-label">Core {{ index + 1 }}</span>
            <span class="core-value">{{ core.toFixed(1) }}%</span>
          </div>
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: core + '%', backgroundColor: getColorByCpuUsage(core) }"></div>
          </div>
        </div>
      </div>
    </div>

    <!-- Detalhes de Memória -->
    <div class="detail-section">
      <h3 class="detail-title">Detalhes de Memória</h3>
      <div class="memory-details card">
        <div class="memory-item">
          <span class="memory-label">Total:</span>
          <span class="memory-value">{{ systemData.memory.total_gb }} GB</span>
        </div>
        <div class="memory-item">
          <span class="memory-label">Usado:</span>
          <span class="memory-value">{{ systemData.memory.used_gb }} GB</span>
        </div>
        <div class="memory-item">
          <span class="memory-label">Disponível:</span>
          <span class="memory-value">{{ systemData.memory.available_gb }} GB</span>
        </div>
      </div>
    </div>

    <!-- Discos -->
    <div class="detail-section">
      <h3 class="detail-title">Discos</h3>
      <div class="disks-grid">
        <div v-for="disk in systemData.disks" :key="disk.device" class="disk-card card">
          <div class="disk-header">
            <h4 class="disk-name">{{ disk.device }}</h4>
            <span class="disk-mount">{{ disk.mountpoint }}</span>
          </div>
          <div class="disk-usage">
            <div class="progress-bar">
              <div class="progress-fill" :style="{ width: disk.percent + '%', backgroundColor: getColorByDiskUsage(disk.percent) }"></div>
            </div>
            <div class="disk-stats">
              <span>{{ disk.used_gb }} GB / {{ disk.total_gb }} GB</span>
              <span class="disk-percent">{{ disk.percent.toFixed(1) }}%</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import MetricCard from './MetricCard.vue';
import SystemController from '../Utils/SystemController';

export default {
  name: 'MonitoringSection',
  components: {
    MetricCard
  },
  data() {
    return {
      autoRefresh: true,
      refreshInterval: null,
      systemData: {
        cpu: {
          percent_total: 0,
          percent_per_core: []
        },
        memory: {
          total_gb: 0,
          used_gb: 0,
          available_gb: 0,
          percent: 0
        },
        disks: [],
        network: {
          bytes_sent_gb: 0,
          bytes_recv_gb: 0
        },
        processCount: 0
      }
    }
  },
  mounted() {
    this.loadSystemData();
    if (this.autoRefresh) {
      this.startAutoRefresh();
    }
  },
  beforeUnmount() {
    this.stopAutoRefresh();
  },
  methods: {
    async loadSystemData() {
      try {
        const controller = new SystemController();
        this.systemData = await controller.getAllSystemData();
      } catch (error) {
        console.error('Erro ao carregar dados do sistema:', error);
      }
    },
    toggleAutoRefresh() {
      this.autoRefresh = !this.autoRefresh;
      if (this.autoRefresh) {
        this.startAutoRefresh();
      } else {
        this.stopAutoRefresh();
      }
    },
    startAutoRefresh() {
      this.refreshInterval = setInterval(() => {
        this.loadSystemData();
      }, 3000);
    },
    stopAutoRefresh() {
      if (this.refreshInterval) {
        clearInterval(this.refreshInterval);
        this.refreshInterval = null;
      }
    },
    getColorByCpuUsage(percent) {
      if (percent < 50) return 'var(--color-success)';
      if (percent < 75) return 'var(--color-warning)';
      return 'var(--color-danger)';
    },
    getColorByDiskUsage(percent) {
      if (percent < 70) return 'var(--color-success)';
      if (percent < 85) return 'var(--color-warning)';
      return 'var(--color-danger)';
    }
  }
}
</script>

<style scoped>
.monitoring-section {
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

.section-actions {
  display: flex;
  gap: 0.75rem;
}

.icon {
  margin-right: 0.5rem;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.detail-section {
  margin-bottom: 2rem;
}

.detail-title {
  font-size: 1.25rem;
  font-weight: 600;
  margin-bottom: 1rem;
}

.cpu-cores {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 1rem;
}

.core-item {
  padding: 1rem;
  background-color: var(--color-bg-card);
  border-radius: 0.5rem;
  border: 1px solid var(--color-border);
}

.core-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}

.core-label {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.core-value {
  font-weight: 600;
}

.progress-bar {
  height: 8px;
  background-color: var(--color-bg-hover);
  border-radius: 4px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  transition: width 0.3s ease;
}

.memory-details {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
}

.memory-item {
  display: flex;
  justify-content: space-between;
}

.memory-label {
  color: var(--color-text-secondary);
}

.memory-value {
  font-weight: 600;
}

.disks-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 1.5rem;
}

.disk-card {
  padding: 1.5rem;
}

.disk-header {
  margin-bottom: 1rem;
}

.disk-name {
  font-size: 1.125rem;
  font-weight: 600;
  margin-bottom: 0.25rem;
}

.disk-mount {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.disk-usage {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.disk-stats {
  display: flex;
  justify-content: space-between;
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.disk-percent {
  font-weight: 600;
  color: var(--color-text-primary);
}
</style>
