<template>
  <div class="monitoring-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// TELEMETRIA DE AGENTES</span>
        <h2 class="section-title">Monitoramento de Agentes</h2>
        <p class="section-description">Acompanhe em tempo real os hosts monitorados pelos agentes InsightUtil.</p>
      </div>

      <div class="section-actions">
        <div class="status-pills">
          <span class="badge online">{{ summary.online }} online</span>
          <span class="badge warning">{{ summary.warning }} inativos</span>
          <span class="badge offline">{{ summary.offline }} offline</span>
        </div>

        <button
          type="button"
          class="btn btn-secondary"
          :disabled="downloadingAgent"
          title="Baixar instalador Windows (.MSI) para conectar novos hosts nesta instância"
          @click="baixarAgenteMsi"
        >
          {{ downloadingAgent ? 'Baixando MSI...' : 'Baixar Agente (.MSI)' }}
        </button>

        <button
          :class="['btn', autoRefresh ? 'btn-primary' : 'btn-secondary']"
          @click="toggleAutoRefresh"
        >
          <svg :class="['icon', { spin: autoRefresh }]" width="14" height="14" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M1 4v6h6M23 20v-6h-6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          {{ autoRefresh ? 'Auto Refresh' : 'Manual' }}
        </button>
      </div>
    </div>

    <!-- Feedback do download de MSI -->
    <div v-if="downloadFeedback" :class="['msi-feedback-banner', downloadFeedbackType]">
      <span>{{ downloadFeedback }}</span>
      <button type="button" class="msi-feedback-close" @click="downloadFeedback = ''">&times;</button>
    </div>

    <!-- Estado de carregamento -->
    <div v-if="loading" class="loading-state card">
      <div class="spinner"></div>
      <p>Carregando agentes...</p>
    </div>

    <!-- Estado vazio: nenhum agente registrado -->
    <div v-else-if="hosts.length === 0" class="empty-state card">
      <svg width="40" height="40" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M9 19v-6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2zm0 0V9a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v10m-6 0a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2m0 0V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-2a2 2 0 0 1-2-2z" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      <h3>Nenhum agente registrado</h3>
      <p>Instale o agente nas máquinas que deseja monitorar.</p>
    </div>

    <template v-else>
      <!-- Resumo geral -->
      <div class="metrics-grid summary-grid">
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
          <h3 class="detail-title">// HOSTS MONITORADOS</h3>
          <select v-model="filtroSetor" class="setting-select">
            <option value="">Todos os setores</option>
            <option value="sem_setor">Sem setor atribuído</option>
            <option v-for="s in setores" :key="s.id_setor" :value="s.id_setor">{{ s.nome }}</option>
          </select>
        </div>
        <div v-if="filteredHosts.length === 0" class="empty-state card">
          <h3>Nenhum host vinculado a este setor</h3>
          <p>Vincule hosts no card de monitoramento ou em Configurações → Setores.</p>
        </div>

        <div v-else class="hosts-grid">
          <div
            v-for="host in filteredHosts"
            :key="host.id_host"
            :class="['host-card', 'card', { selected: selectedHost && selectedHost.id_host === host.id_host, disconnected: !isHostOnline(host) }]"
            @click="selectHost(host.id_host)"
          >
            <div class="host-header">
              <div class="host-info">
                <h4 class="host-name">{{ host.nome }}</h4>
                <div class="host-meta">
                  <span class="host-ip">{{ host.ip }}</span>
                  <span v-if="host.id_setor" class="badge med host-setor-badge">{{ nomeSetor(host.id_setor) }}</span>
                </div>
              </div>
              <div class="host-header-actions" @click.stop>
                <span :class="['badge', 'host-status-badge', host.status]">
                  <span class="status-dot" :style="{ backgroundColor: statusColor(host.status) }"></span>
                  {{ statusText(host.status) }}
                </span>
                <button
                  type="button"
                  :class="['sector-arrow-btn', { open: openSectorMenuHostId === host.id_host }]"
                  title="Vincular a um setor"
                  aria-label="Vincular a um setor"
                  :aria-expanded="openSectorMenuHostId === host.id_host"
                  @click="toggleCardSectorMenu(host.id_host)"
                >
                  <svg
                    :class="['chevron-icon', { open: openSectorMenuHostId === host.id_host }]"
                    width="14"
                    height="14"
                    viewBox="0 0 24 24"
                    fill="none"
                  >
                    <path d="M6 9l6 6 6-6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </button>
              </div>
            </div>

            <!-- Menu de vínculo com setor aberto pela seta ao lado do status -->
            <div v-if="openSectorMenuHostId === host.id_host" class="card-sector-dropdown" @click.stop>
              <label class="card-sector-label">Vincular a setor</label>
              <select
                class="setting-select card-sector-select"
                :value="host.id_setor || ''"
                :disabled="assigningHostId === host.id_host"
                @change="atribuirSetor(host.id_host, $event.target.value)"
              >
                <option value="">Sem setor</option>
                <option v-for="s in setoresAtivos" :key="s.id_setor" :value="s.id_setor">{{ s.nome }}</option>
              </select>
            </div>

            <div class="host-metrics-mini">
              <div class="mini-metric">
                <span class="mini-label">CPU</span>
                <span :class="['mini-value', { muted: !isHostOnline(host) }]">
                  {{ isHostOnline(host) ? `${metricValue(host, 'cpu_uso').toFixed(1)}%` : '—' }}
                </span>
              </div>
              <div class="mini-metric">
                <span class="mini-label">RAM</span>
                <span :class="['mini-value', { muted: !isHostOnline(host) }]">
                  {{ isHostOnline(host) ? `${metricValue(host, 'ram_uso').toFixed(1)}%` : '—' }}
                </span>
              </div>
              <div class="mini-metric">
                <span class="mini-label">Disco</span>
                <span :class="['mini-value', { muted: !isHostOnline(host) }]">
                  {{ isHostOnline(host) ? `${metricValue(host, 'disco_uso').toFixed(1)}%` : '—' }}
                </span>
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
        <h3 class="detail-title">// DETALHES — {{ selectedHost.nome }}</h3>

        <div v-if="!isHostOnline(selectedHost)" class="offline-telemetry-notice">
          Host desconectado — sem coleta de telemetria ativa no momento.
        </div>

        <div class="metrics-grid">
          <MetricCard
            title="CPU"
            :value="isHostOnline(selectedHost) ? metricValue(selectedHost, 'cpu_uso') : null"
            unit="%"
            icon="cpu"
          />
          <MetricCard
            title="Memória RAM"
            :value="isHostOnline(selectedHost) ? metricValue(selectedHost, 'ram_uso') : null"
            unit="%"
            icon="memory"
          />
          <MetricCard
            title="Disco"
            :value="isHostOnline(selectedHost) ? metricValue(selectedHost, 'disco_uso') : null"
            unit="%"
            icon="network"
          />
          <MetricCard
            title="Processos"
            :value="isHostOnline(selectedHost) ? metricValue(selectedHost, 'processos_total') : null"
            unit=""
            icon="process"
          />
        </div>

        <!-- Hardware do host (cadastro) -->
        <div class="detail-section">
          <div class="panel-header-row">
            <span class="status-dot-glow"></span>
            <h4 class="detail-subtitle">HARDWARE DO AGENTE</h4>
          </div>
          <div class="host-details panel">
            <div class="detail-item">
              <span class="detail-label">Sistema Operacional:</span>
              <span class="detail-value font-mono">{{ selectedHost.sistema_operacional }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">CPU:</span>
              <span class="detail-value font-mono">{{ selectedHost.cpu_modelo }} ({{ selectedHost.cpu_nucleos }} núcleos)</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">RAM Total:</span>
              <span class="detail-value font-mono">{{ selectedHost.ram_total_gb }} GB</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">Armazenamento Total:</span>
              <span class="detail-value font-mono">{{ selectedHost.armazenamento_total_gb }} GB</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">MAC Address:</span>
              <span class="detail-value font-mono">{{ selectedHost.mac_address }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">ID do Host:</span>
              <span class="detail-value font-mono">#{{ selectedHost.id_host }}</span>
            </div>
            <div class="detail-item">
              <span class="detail-label">Setor:</span>
              <span class="detail-value font-mono">{{ nomeSetor(selectedHost.id_setor) || 'Sem setor' }}</span>
            </div>
          </div>
        </div>

        <!-- Uso de recursos (barras) -->
        <div class="detail-section">
          <div class="panel-header-row">
            <span class="status-dot-glow"></span>
            <h4 class="detail-subtitle">USO DE RECURSOS</h4>
          </div>
          <div class="resource-bars panel">
            <div class="resource-item">
              <div class="resource-header">
                <span class="resource-label">CPU</span>
                <span class="resource-value">{{ isHostOnline(selectedHost) ? `${metricValue(selectedHost, 'cpu_uso').toFixed(1)}%` : '—' }}</span>
              </div>
              <div class="progress-bar">
                <div
                  class="progress-fill"
                  :style="{
                    width: isHostOnline(selectedHost) ? Math.min(metricValue(selectedHost, 'cpu_uso'), 100) + '%' : '0%',
                    backgroundColor: colorByUsage(metricValue(selectedHost, 'cpu_uso'), Math.max(cpuThreshold - 20, 40), cpuThreshold)
                  }"
                ></div>
              </div>
            </div>

            <div class="resource-item">
              <div class="resource-header">
                <span class="resource-label">Memória RAM</span>
                <span class="resource-value">{{ isHostOnline(selectedHost) ? `${metricValue(selectedHost, 'ram_uso').toFixed(1)}%` : '—' }}</span>
              </div>
              <div class="progress-bar">
                <div
                  class="progress-fill"
                  :style="{
                    width: isHostOnline(selectedHost) ? Math.min(metricValue(selectedHost, 'ram_uso'), 100) + '%' : '0%',
                    backgroundColor: colorByUsage(metricValue(selectedHost, 'ram_uso'), Math.max(memoryThreshold - 15, 50), memoryThreshold)
                  }"
                ></div>
              </div>
            </div>

            <div class="resource-item">
              <div class="resource-header">
                <span class="resource-label">Disco</span>
                <span class="resource-value">{{ isHostOnline(selectedHost) ? `${metricValue(selectedHost, 'disco_uso').toFixed(1)}%` : '—' }}</span>
              </div>
              <div class="progress-bar">
                <div
                  class="progress-fill"
                  :style="{
                    width: isHostOnline(selectedHost) ? Math.min(metricValue(selectedHost, 'disco_uso'), 100) + '%' : '0%',
                    backgroundColor: colorByUsage(metricValue(selectedHost, 'disco_uso'), 70, 85)
                  }"
                ></div>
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
import { getSettings, onSettingsChanged } from '../Utils/settingsStore';

export default {
  name: 'MonitoringSection',
  components: {
    MetricCard
  },
  data() {
    const cfg = getSettings();
    return {
      autoRefresh: cfg.autoUpdate,
      refreshIntervalMs: cfg.refreshInterval,
      cpuThreshold: cfg.cpuThreshold,
      memoryThreshold: cfg.memoryThreshold,
      unsubscribeSettings: null,
      refreshInterval: null,
      loading: true,
      model: new SystemModel(),
      hosts: [],
      selectedHostId: null,
      error: null,
      downloadingAgent: false,
      downloadFeedback: '',
      downloadFeedbackType: 'info',
      openSectorMenuHostId: null,
      assigningHostId: null,
      setores: [],
      filtroSetor: ''
    };
  },
  watch: {
    filtroSetor() {
      this.openSectorMenuHostId = null;
      if (this.filteredHosts.length === 0) {
        this.selectedHostId = null;
      } else if (!this.filteredHosts.some(h => h.id_host === this.selectedHostId)) {
        const firstOnline = this.filteredHosts.find(h => h.status === 'online');
        this.selectedHostId = (firstOnline || this.filteredHosts[0]).id_host;
      }
    }
  },
  computed: {
    summary() {
      const total = this.hosts.length;
      const online = this.hosts.filter(h => h.status === 'online').length;
      const warning = this.hosts.filter(h => h.status === 'warning').length;
      const offline = this.hosts.filter(h => h.status === 'offline' || h.status === 'unknown').length;
      return { total, online, warning, offline };
    },
    setoresAtivos() {
      return this.setores.filter(s => s.ativo);
    },
    filteredHosts() {
      if (this.filtroSetor === '') return this.hosts;
      if (this.filtroSetor === 'sem_setor') return this.hosts.filter(h => !h.id_setor);
      return this.hosts.filter(h => h.id_setor === Number(this.filtroSetor));
    },
    selectedHost() {
      if (this.filteredHosts.length === 0) return null;
      return this.filteredHosts.find(h => h.id_host === this.selectedHostId) || this.filteredHosts[0];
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
    this.unsubscribeSettings = onSettingsChanged((cfg) => {
      this.refreshIntervalMs = cfg.refreshInterval;
      this.cpuThreshold = cfg.cpuThreshold;
      this.memoryThreshold = cfg.memoryThreshold;
      this.autoRefresh = cfg.autoUpdate;
      if (this.autoRefresh) {
        this.startAutoRefresh();
      } else {
        this.stopAutoRefresh();
      }
    });
  },
  beforeUnmount() {
    this.stopAutoRefresh();
    if (this.unsubscribeSettings) this.unsubscribeSettings();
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
    isHostOnline(host) {
      return Boolean(host && host.status === 'online');
    },
    toggleCardSectorMenu(idHost) {
      this.openSectorMenuHostId = this.openSectorMenuHostId === idHost ? null : idHost;
    },
    async atribuirSetor(idHost, idSetor) {
      this.assigningHostId = idHost;
      try {
        const controller = new SystemController();
        const setVal = idSetor === '' ? null : Number(idSetor);
        const atualizado = await controller.atribuirSetor(idHost, setVal);
        const target = this.hosts.find(h => h.id_host === idHost);
        if (target) {
          target.id_setor = atualizado.id_setor ?? setVal;
        }
        this.openSectorMenuHostId = null;
        const nomeDestino = setVal ? (this.nomeSetor(setVal) || `Setor #${setVal}`) : 'Sem setor';
        this.downloadFeedback = `Host "${atualizado.nome || target?.nome || idHost}" vinculado a ${nomeDestino}.`;
        this.downloadFeedbackType = 'success';
        await Promise.all([this.loadSystemData(), this.carregarSetores()]);
      } catch (e) {
        this.downloadFeedback = `Erro ao vincular setor: ${e.message}`;
        this.downloadFeedbackType = 'error';
      } finally {
        this.assigningHostId = null;
      }
    },
    selectHost(idHost) {
      this.selectedHostId = idHost;
    },
    async baixarAgenteMsi() {
      this.downloadingAgent = true;
      this.downloadFeedback = '';
      try {
        const controller = new SystemController();
        const filename = await controller.baixarInstaladorMsi('agente');
        this.downloadFeedback = `Download de "${filename}" iniciado.`;
        this.downloadFeedbackType = 'success';
      } catch (e) {
        this.downloadFeedback = e.message || 'Não foi possível baixar o instalador do agente.';
        this.downloadFeedbackType = 'error';
      } finally {
        this.downloadingAgent = false;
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
      this.stopAutoRefresh();
      this.refreshInterval = setInterval(() => {
        this.loadSystemData();
      }, this.refreshIntervalMs || 4000);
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
      const diffMs = Math.max(Date.now() - new Date(ts).getTime(), 0);
      const sec = Math.floor(diffMs / 1000);
      if (sec < 60) return `há ${sec}s`;
      const min = Math.floor(sec / 60);
      if (min < 60) return `há ${min}min`;
      const hr = Math.floor(min / 60);
      return `há ${hr}h`;
    },
    colorByUsage(percent, warnThreshold, critThreshold) {
      if (percent < warnThreshold) return 'var(--lime-500)';
      if (percent < critThreshold) return 'var(--high-text)';
      return 'var(--crit-text)';
    }
  }
}
</script>

<style scoped>
.monitoring-section {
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

.section-actions {
  display: flex;
  gap: var(--space-10);
  align-items: center;
  flex-wrap: wrap;
}

.status-pills {
  display: flex;
  gap: var(--space-6);
  flex-wrap: wrap;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-14);
}

.summary-grid {
  grid-template-columns: repeat(3, 1fr);
}

/* Estados de carregamento e vazio */
.loading-state,
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--space-32) var(--space-24);
  text-align: center;
  gap: var(--space-12);
  color: var(--text-secondary);
}

.empty-state {
  border-style: dashed;
  opacity: 0.68;
}

.empty-state svg {
  color: var(--text-muted);
}

.empty-state h3 {
  font-family: var(--font-sans);
  font-size: var(--fs-card-title);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.spinner {
  width: var(--space-28);
  height: var(--space-28);
  border: 2px solid var(--border-card);
  border-top-color: var(--lime-400);
  border-radius: var(--radius-dot);
  animation: spin 0.7s linear infinite;
}

.detail-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-14);
}

.detail-title {
  font-family: var(--font-mono);
  font-size: var(--fs-section-head);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-wide);
  text-transform: uppercase;
}

.panel-header-row {
  display: flex;
  align-items: center;
  gap: var(--space-8);
}

.detail-subtitle {
  font-family: var(--font-mono);
  font-size: var(--fs-section-head);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-wide);
  text-transform: uppercase;
}

.section-flex-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
}

.setting-select {
  padding: var(--space-6) var(--space-12);
  background-color: var(--bg-card);
  border: 1px solid var(--border-card);
  border-radius: var(--radius-control);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: var(--fs-topbar-meta);
  outline: none;
  transition: border-color var(--transition-fast);
}

.setting-select:focus {
  border-color: var(--lime-border);
}

/* Grid de hosts */
.hosts-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: var(--space-14);
}

.host-card {
  padding: var(--space-18) var(--space-20);
  cursor: pointer;
  border: 1px solid var(--border-card);
  transition: border-color var(--transition-fast), background-color var(--transition-fast);
}

.host-card:hover {
  border-color: var(--border-card-hover);
  background-color: var(--bg-card-hover);
}

.host-card.selected {
  border-color: var(--lime-border);
  border-left: 3px solid var(--lime-500);
  background-color: var(--bg-card-hover);
}

.host-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-10);
  margin-bottom: var(--space-14);
}

.host-info {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.host-name {
  font-family: var(--font-mono);
  font-size: var(--fs-card-title);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.host-meta {
  display: flex;
  gap: var(--space-8);
  align-items: center;
  flex-wrap: wrap;
}

.host-ip {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.host-status-badge .status-dot {
  width: var(--space-6);
  height: var(--space-6);
  border-radius: var(--radius-dot);
}

.host-status-badge.unknown {
  background-color: var(--bg-chip);
  border-color: var(--border-subtle);
  color: var(--text-muted);
}

.host-metrics-mini {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-10);
  margin-bottom: var(--space-12);
  padding: var(--space-10) 0;
  border-top: 1px solid var(--border-subtle);
  border-bottom: 1px solid var(--border-subtle);
}

.mini-metric {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.mini-label {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-label);
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: var(--ls-wide);
}

.mini-value {
  font-family: var(--font-mono);
  font-size: var(--fs-body);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.host-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  color: var(--text-muted);
}

/* Detalhes do host */
.host-details {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-16);
  padding: var(--space-18) var(--space-20);
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.detail-label {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-label);
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: var(--ls-wide);
}

.detail-value {
  font-size: var(--fs-body);
  color: var(--text-primary);
}

/* Barras de recursos */
.resource-bars {
  display: flex;
  flex-direction: column;
  gap: var(--space-16);
  padding: var(--space-18) var(--space-20);
}

.resource-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.resource-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-family: var(--font-mono);
  font-size: var(--fs-progress-lbl);
  text-transform: uppercase;
  letter-spacing: var(--ls-wide);
}

.resource-label {
  color: var(--text-secondary);
}

.resource-value {
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.progress-bar {
  height: var(--progress-height);
  background-color: var(--bg-progress);
  border-radius: var(--radius-pill);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  border-radius: var(--radius-pill);
  transition: width var(--transition-progress);
}

.msi-feedback-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-12);
  padding: 12px 16px;
  margin-bottom: var(--space-20);
  border-radius: var(--radius-card);
  font-size: var(--fs-sm);
  border: 1px solid var(--border-card);
  background-color: var(--bg-card);
  color: var(--text-primary);
}

.msi-feedback-banner.success {
  border-color: rgba(163, 230, 53, 0.45);
  background-color: rgba(163, 230, 53, 0.08);
  color: var(--accent-lime);
}

.msi-feedback-banner.error {
  border-color: rgba(248, 113, 113, 0.45);
  background-color: rgba(248, 113, 113, 0.1);
  color: #fca5a5;
}

.msi-feedback-close {
  background: transparent;
  border: none;
  color: inherit;
  font-size: 18px;
  line-height: 1;
  cursor: pointer;
  padding: 0 4px;
}

.host-card.disconnected {
  opacity: 0.85;
}

.mini-value.muted {
  color: var(--text-muted);
}

.host-header-actions {
  display: inline-flex;
  align-items: center;
  gap: var(--space-6);
  flex-shrink: 0;
}

.sector-arrow-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border-radius: var(--radius-control);
  border: 1px solid var(--border-subtle);
  background-color: var(--bg-panel);
  color: var(--text-secondary);
  cursor: pointer;
  transition: border-color var(--transition-fast), color var(--transition-fast), background-color var(--transition-fast);
}

.sector-arrow-btn:hover,
.sector-arrow-btn.open {
  border-color: var(--lime-border);
  background-color: var(--lime-bg);
  color: var(--lime-400);
}

.chevron-icon {
  transition: transform 0.18s ease;
}

.chevron-icon.open {
  transform: rotate(180deg);
}

.card-sector-dropdown {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  padding: var(--space-10);
  border-radius: var(--radius-control);
  border: 1px solid var(--border-subtle);
  background-color: var(--bg-panel);
}

.card-sector-label {
  font-family: var(--font-mono);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
}

.card-sector-select {
  width: 100%;
}

.offline-telemetry-notice {
  padding: 10px 14px;
  margin-bottom: var(--space-14);
  border-radius: var(--radius-control);
  border: 1px solid var(--border-subtle);
  background-color: var(--bg-panel);
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 12px;
}

@media (max-width: 920px) {
  .metrics-grid,
  .summary-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 540px) {
  .metrics-grid,
  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>
