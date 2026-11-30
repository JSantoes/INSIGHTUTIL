<template>
  <div class="monitoring-section">
    <div class="section-header">
      <div>
        <h2 class="section-title">Monitoramento de Agentes</h2>
        <p class="section-description">Acompanhe em tempo real os hosts monitorados pelos agentes InsightUtil.</p>
      </div>

      <div class="section-actions">
        <div class="status-pills">
          <span class="status-pill online">{{ summary.online }} online</span>
          <span class="status-pill warning">{{ summary.warning }} inativos</span>
          <span class="status-pill offline">{{ summary.offline }} offline</span>
        </div>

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

    <!-- Estado de carregamento -->
    <div v-if="loading" class="loading-state card">
      <div class="spinner"></div>
      <p>Carregando agentes...</p>
    </div>

    <!-- Estado vazio: nenhum agente registrado -->
    <div v-else-if="hosts.length === 0" class="empty-state card">
      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M9 19v-6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2zm0 0V9a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v10m-6 0a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2m0 0V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-2a2 2 0 0 1-2-2z" stroke="currentColor" stroke-width="1.5"/>
      </svg>
      <h3>Nenhum agente registrado</h3>
      <p>Execute o agente (<code>agenteV0.2.py</code>) nas máquinas que deseja monitorar.</p>
    </div>

    <template v-else>
      <!-- Resumo geral -->
      <div class="metrics-grid">
        <MetricCard
          title="Agentes Ativos"
          :value="summary.online"
          unit=""
          icon="process"
        />
        <MetricCard
          title="Total de Hosts"
          :value="summary.total"
          unit=""
          icon="cpu"
        />
        <MetricCard
          title="Agentes Offline"
          :value="summary.offline"
          unit=""
          icon="network"
        />
      </div>

      <!-- Lista de agentes (hosts) -->
      <div class="detail-section">
        <div class="section-flex-header">
          <h3 class="detail-title">Hosts Monitorados</h3>
          <select v-model="filtroSetor" class="setting-select">
            <option value="">Todos os setores</option>
            <option value="sem_setor">Sem setor atribuído</option>
            <option v-for="s in setores" :key="s.id_setor" :value="s.id_setor">{{ s.nome }}</option>
          </select>
        </div>
        <div class="hosts-grid">
          <div
            v-for="host in filteredHosts"
            :key="host.id_host"
            :class="['host-card', 'card', { selected: selectedHostId === host.id_host }]"
            @click="selectHost(host.id_host)"
          >
            <div class="host-header">
              <div class="host-info">
                <h4 class="host-name">{{ host.nome }}</h4>
                <div class="host-meta">
                  <span class="host-ip">{{ host.ip }}</span>
                  <span v-if="host.id_setor" class="host-setor-badge">{{ nomeSetor(host.id_setor) }}</span>
                </div>
              </div>
              <span :class="['host-status-badge', host.status]">
                <span class="status-dot" :style="{ backgroundColor: statusColor(host.status) }"></span>
                {{ statusText(host.status) }}
              </span>
            </div>

            <div class="host-metrics-mini">
              <div class="mini-metric">
                <span class="mini-label">CPU</span>
                <span class="mini-value">{{ metricValue(host, 'cpu_uso').toFixed(1) }}%</span>
              </div>
              <div class="mini-metric">
                <span class="mini-label">RAM</span>
                <span class="mini-value">{{ metricValue(host, 'ram_uso').toFixed(1) }}%</span>
              </div>
              <div class="mini-metric">
                <span class="mini-label">Disco</span>
                <span class="mini-value">{{ metricValue(host, 'disco_uso').toFixed(1) }}%</span>
              </div>
            </div>

            <div class="host-footer">
              <span class="host-mac">MAC: {{ host.mac_address }}</span>
              <span class="host-last-seen">{{ lastSeen(host) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Detalhes do host selecionado -->
      <div v-if="selectedHost" class="detail-section">
        <h3 class="detail-title">Detalhes — {{ selectedHost.nome }}</h3>

        <div class="metrics-grid">
          <MetricCard
            title="CPU"
            :value="metricValue(selectedHost, 'cpu_uso')"
            unit="%"
            icon="cpu"
          />
          <MetricCard
            title="Memória RAM"
            :value="metricValue(selectedHost, 'ram_uso')"
            unit="%"
            icon="memory"
          />
          <MetricCard
            title="Disco"
            :value="metricValue(selectedHost, 'disco_uso')"
            unit="%"
            icon="network"
          />
          <MetricCard
            title="Processos"
            :value="metricValue(selectedHost, 'processos_total')"
            unit=""
            icon="process"
          />
        </div>

        <!-- Hardware do host (cadastro) -->
        <div class="detail-section">
          <h4 class="detail-subtitle">Hardware do Agente</h4>
          <div class="host-details card">
            <div class="detail-item">
              <span class="detail-label">Sistema Operacional:</span>
              <span class="detail-value">{{ selectedHost.sistema_operacional }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">CPU:</span>
              <span class="detail-value">{{ selectedHost.cpu_modelo }} ({{ selectedHost.cpu_nucleos }} núcleos)</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">RAM Total:</span>
              <span class="detail-value">{{ selectedHost.ram_total_gb }} GB</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">Armazenamento Total:</span>
              <span class="detail-value">{{ selectedHost.armazenamento_total_gb }} GB</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">MAC Address:</span>
              <span class="detail-value">{{ selectedHost.mac_address }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">ID do Host:</span>
              <span class="detail-value">#{{ selectedHost.id_host }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">Setor:</span>
              <div class="setor-select-wrapper">
                <select 
                  class="setting-select" 
                  :value="selectedHost.id_setor || ''" 
                  @change="atribuirSetor(selectedHost.id_host, $event.target.value)"
                >
                  <option value="">(Nenhum)</option>
                  <option v-for="s in setores" :key="s.id_setor" :value="s.id_setor">{{ s.nome }}</option>
                </select>
              </div>
            </div>
          </div>
        </div>

        <!-- Uso de recursos (barras) -->
        <div class="detail-section">
          <h4 class="detail-subtitle">Uso de Recursos</h4>
          <div class="resource-bars card">
            <div class="resource-item">
              <div class="resource-header">
                <span class="resource-label">CPU</span>
                <span class="resource-value">{{ metricValue(selectedHost, 'cpu_uso').toFixed(1) }}%</span>
              </div>
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: metricValue(selectedHost, 'cpu_uso') + '%', backgroundColor: colorByUsage(metricValue(selectedHost, 'cpu_uso'), 50, 75) }"></div>
              </div>
            </div>

            <div class="resource-item">
              <div class="resource-header">
                <span class="resource-label">Memória RAM</span>
                <span class="resource-value">{{ metricValue(selectedHost, 'ram_uso').toFixed(1) }}%</span>
              </div>
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: metricValue(selectedHost, 'ram_uso') + '%', backgroundColor: colorByUsage(metricValue(selectedHost, 'ram_uso'), 70, 85) }"></div>
              </div>
            </div>

            <div class="resource-item">
              <div class="resource-header">
                <span class="resource-label">Disco</span>
                <span class="resource-value">{{ metricValue(selectedHost, 'disco_uso').toFixed(1) }}%</span>
              </div>
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: metricValue(selectedHost, 'disco_uso') + '%', backgroundColor: colorByUsage(metricValue(selectedHost, 'disco_uso'), 70, 85) }"></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script>
import MetricCard from './MetricCard.vue';
import SystemController from '../Utils/SystemController';
import SystemModel from '../Utils/SystemModel';

export default {
  name: 'MonitoringSection',
  components: {
    MetricCard
  },
  data() {
    return {
      autoRefresh: true,
      refreshInterval: null,
      loading: true,
      model: new SystemModel(),
      hosts: [],
      selectedHostId: null,
      error: null,
      setores: [],
      filtroSetor: ''
    };
  },
  computed: {
    summary() {
      const total = this.hosts.length;
      const online = this.hosts.filter(h => h.status === 'online').length;
      const warning = this.hosts.filter(h => h.status === 'warning').length;
      const offline = this.hosts.filter(h => h.status === 'offline').length;
      return { total, online, warning, offline };
    },
    filteredHosts() {
      if (this.filtroSetor === '') return this.hosts;
      if (this.filtroSetor === 'sem_setor') return this.hosts.filter(h => !h.id_setor);
      return this.hosts.filter(h => h.id_setor === Number(this.filtroSetor));
    },
    selectedHost() {
      return this.hosts.find(h => h.id_host === this.selectedHostId) || null;
    }
  },
  mounted() {
    this.carregarSetores();
    this.loadSystemData().then(() => {
      // Seleciona automaticamente o primeiro host online (ou o primeiro disponível)
      if (this.hosts.length > 0 && this.selectedHostId === null) {
        const firstOnline = this.hosts.find(h => h.status === 'online');
        this.selectedHostId = (firstOnline || this.hosts[0]).id_host;
      }
    });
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
        const data = await controller.getAllSystemData();
        this.model.update(data);
        this.hosts = this.model.getHosts();
        this.error = null;
      } catch (error) {
        console.error('Erro ao carregar dados do sistema:', error);
        this.error = 'Falha ao conectar com a API.';
      } finally {
        this.loading = false;
      }
    },
    async carregarSetores() {
      try {
        const controller = new SystemController();
        this.setores = await controller.getSetores();
      } catch (e) {
        console.error(e);
      }
    },
    async atribuirSetor(idHost, idSetor) {
      try {
        const controller = new SystemController();
        const setVal = idSetor === '' ? null : Number(idSetor);
        await controller.atribuirSetor(idHost, setVal);
        await this.loadSystemData();
      } catch (e) {
        alert('Erro ao atribuir setor: ' + e.message);
      }
    },
    selectHost(idHost) {
      this.selectedHostId = idHost;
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
      // 4s para acompanhar o intervalo do agente v0.2
      this.refreshInterval = setInterval(() => {
        this.loadSystemData();
      }, 4000);
    },
    stopAutoRefresh() {
      if (this.refreshInterval) {
        clearInterval(this.refreshInterval);
        this.refreshInterval = null;
      }
    },
    metricValue(host, tipoMetrica) {
      const m = host?.metricas?.[tipoMetrica];
      return m ? Number(m.valor) || 0 : 0;
    },
    statusColor(status) {
      return this.model.getStatusColor(status);
    },
    statusText(status) {
      return this.model.getStatusText(status);
    },
    nomeSetor(idSetor) {
      if (!idSetor) return null;
      const s = this.setores.find(s => s.id_setor === idSetor);
      return s ? s.nome : null;
    },
    lastSeen(host) {
      let ts = null;
      const metricas = host?.metricas || {};
      for (const chave of Object.keys(metricas)) {
        const t = metricas[chave]?.data_coleta;
        if (t && (!ts || new Date(t) > new Date(ts))) ts = t;
      }
      if (!ts) return 'Sem dados';
      const diffMs = Date.now() - new Date(ts).getTime();
      const sec = Math.floor(diffMs / 1000);
      if (sec < 60) return `há ${sec}s`;
      const min = Math.floor(sec / 60);
      if (min < 60) return `há ${min}min`;
      const hr = Math.floor(min / 60);
      return `há ${hr}h`;
    },
    colorByUsage(percent, warnThreshold, critThreshold) {
      if (percent < warnThreshold) return 'var(--color-success)';
      if (percent < critThreshold) return 'var(--color-warning)';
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
  gap: 1rem;
  flex-wrap: wrap;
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
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}

.status-pills {
  display: flex;
  gap: 0.5rem;
}

.status-pill {
  padding: 0.25rem 0.75rem;
  border-radius: 0.375rem;
  font-size: 0.8125rem;
  font-weight: 600;
}

.status-pill.online {
  background-color: rgba(16, 185, 129, 0.15);
  color: var(--color-success);
}

.status-pill.warning {
  background-color: rgba(245, 158, 11, 0.15);
  color: var(--color-warning);
}

.status-pill.offline {
  background-color: rgba(239, 68, 68, 0.15);
  color: var(--color-danger);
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

/* Estados de carregamento e vazio */
.loading-state,
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 4rem 2rem;
  text-align: center;
  gap: 1rem;
  color: var(--color-text-secondary);
}

.empty-state svg {
  color: var(--color-text-secondary);
  opacity: 0.5;
}

.empty-state h3 {
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--color-text-primary);
}

.empty-state code {
  background-color: var(--color-bg-hover);
  padding: 0.15rem 0.4rem;
  border-radius: 0.25rem;
  font-size: 0.875rem;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--color-bg-hover);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.detail-section {
  margin-bottom: 2rem;
}

.detail-title {
  font-size: 1.25rem;
  font-weight: 600;
  margin-bottom: 1rem;
}

.detail-subtitle {
  font-size: 1.125rem;
  font-weight: 600;
  margin-bottom: 1rem;
  color: var(--color-text-secondary);
}

.section-flex-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.section-flex-header .detail-title {
  margin-bottom: 0;
}

/* Grid de hosts */
.hosts-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 1.5rem;
}

.host-card {
  padding: 1.5rem;
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease;
  border: 2px solid var(--color-border);
}

.host-card:hover {
  transform: translateY(-2px);
  border-color: var(--color-primary);
}

.host-card.selected {
  border-color: var(--color-primary);
  background-color: rgba(59, 130, 246, 0.05);
}

.host-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1rem;
}

.host-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.host-name {
  font-size: 1.125rem;
  font-weight: 600;
}

.host-meta {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

.host-ip {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.host-setor-badge {
  font-size: 0.7rem;
  padding: 0.1rem 0.4rem;
  background-color: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
  border-radius: 0.25rem;
  border: 1px solid rgba(59, 130, 246, 0.2);
}

.host-status-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.25rem 0.6rem;
  border-radius: 0.375rem;
  font-size: 0.75rem;
  font-weight: 600;
  background-color: var(--color-bg-hover);
}

.host-status-badge .status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.host-status-badge.online {
  background-color: rgba(16, 185, 129, 0.15);
  color: var(--color-success);
}

.host-status-badge.warning {
  background-color: rgba(245, 158, 11, 0.15);
  color: var(--color-warning);
}

.host-status-badge.offline {
  background-color: rgba(239, 68, 68, 0.15);
  color: var(--color-danger);
}

.host-status-badge.unknown {
  background-color: var(--color-bg-hover);
  color: var(--color-text-secondary);
}

.host-metrics-mini {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.75rem;
  margin-bottom: 1rem;
  padding: 0.75rem 0;
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

.mini-metric {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.mini-label {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  text-transform: uppercase;
}

.mini-value {
  font-size: 1rem;
  font-weight: 600;
}

.host-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.75rem;
  color: var(--color-text-secondary);
}

.host-mac {
  font-family: monospace;
}

.host-last-seen {
  font-weight: 500;
}

/* Detalhes do host */
.host-details {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1rem;
  padding: 1.5rem;
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.detail-label {
  font-size: 0.8125rem;
  color: var(--color-text-secondary);
}

.detail-value {
  font-weight: 500;
}

/* Barras de recursos */
.resource-bars {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding: 1.5rem;
}

.resource-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.resource-header {
  display: flex;
  justify-content: space-between;
}

.resource-label {
  font-weight: 500;
}

.resource-value {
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
</style>