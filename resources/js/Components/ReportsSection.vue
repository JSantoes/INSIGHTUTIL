<template>
  <div class="reports-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// EXPORTAÇÃO E AUDITORIA</span>
        <h2 class="section-title">Relatórios</h2>
        <p class="section-description">
          Análises operacionais de infraestrutura, rede e setores com filtros de periodicidade e telemetria.
        </p>
      </div>

      <div class="export-actions">
        <button type="button" class="btn btn-secondary btn-sm" :disabled="loading || !dadosAtuais" @click="exportarCsv">
          Exportar CSV
        </button>
        <button type="button" class="btn btn-primary btn-sm" :disabled="loading || !dadosAtuais" @click="exportarJson">
          Exportar JSON
        </button>
      </div>
    </div>

    <!-- Seletor dos 3 Relatórios -->
    <div class="report-tabs">
      <button
        v-for="tab in reportTabs"
        :key="tab.id"
        type="button"
        :class="['report-tab card', { active: activeTab === tab.id }]"
        @click="selecionarRelatorio(tab.id)"
      >
        <span class="tab-code">// {{ tab.code }}</span>
        <strong class="tab-title">{{ tab.title }}</strong>
        <span class="tab-desc">{{ tab.desc }}</span>
      </button>
    </div>

    <!-- Painel de Filtros (Periodicidade + Filtros Específicos) -->
    <div class="filters-panel panel">
      <div class="filter-row">
        <div class="filter-block">
          <span class="filter-label">Periodicidade</span>
          <div class="chip-group">
            <button
              v-for="p in periodos"
              :key="p.value"
              type="button"
              :class="['chip', { active: filtros.periodo === p.value }]"
              @click="alterarPeriodo(p.value)"
            >
              {{ p.label }}
            </button>
          </div>
        </div>

        <div v-if="filtros.periodo === 'custom'" class="filter-block custom-dates">
          <div>
            <span class="filter-label">De</span>
            <input v-model="filtros.desde" type="datetime-local" class="filter-input" />
          </div>
          <div>
            <span class="filter-label">Até</span>
            <input v-model="filtros.ate" type="datetime-local" class="filter-input" />
          </div>
        </div>

        <div class="filter-block">
          <span class="filter-label">Setor</span>
          <select v-model="filtros.idSetor" class="filter-select" @change="carregarRelatorioAtual">
            <option value="">Todos os setores</option>
            <option v-for="s in setores" :key="s.id_setor" :value="s.id_setor">
              {{ s.nome }}
            </option>
          </select>
        </div>
      </div>

      <!-- Filtros específicos por relatório -->
      <div v-if="activeTab === 'infraestrutura' || activeTab === 'setores'" class="filter-row">
        <div class="filter-block">
          <span class="filter-label">Telemetrias exibidas</span>
          <div class="metrics-toggle-group">
            <button
              v-for="m in metricasOpcoes"
              :key="m.key"
              type="button"
              :class="['metric-chip', { active: filtros.metricas.includes(m.key) }]"
              @click="toggleMetrica(m.key)"
            >
              {{ m.label }}
            </button>
          </div>
        </div>

        <div v-if="activeTab === 'infraestrutura'" class="filter-block">
          <span class="filter-label">Dispositivos</span>
          <label class="inline-check">
            <input type="checkbox" v-model="filtros.somenteOffline" @change="carregarRelatorioAtual" />
            <span>Somente dispositivos offline / inativos</span>
          </label>
        </div>

        <div v-if="activeTab === 'setores'" class="filter-block">
          <span class="filter-label">Ordenar ranking por</span>
          <select v-model="filtros.ordenarPor" class="filter-select" @change="carregarRelatorioAtual">
            <option value="incidentes">Maior taxa de incidentes / alertas</option>
            <option value="offline">Mais dispositivos offline</option>
            <option value="hosts">Total de hosts</option>
            <option value="nome">Ordem alfabética</option>
          </select>
        </div>
      </div>

      <div v-if="activeTab === 'rede'" class="filter-row">
        <div class="filter-block">
          <span class="filter-label">Foco da análise</span>
          <div class="chip-group">
            <button
              v-for="f in redeFocos"
              :key="f.value"
              type="button"
              :class="['chip', { active: filtros.redeFoco === f.value }]"
              @click="filtros.redeFoco = f.value"
            >
              {{ f.label }}
            </button>
          </div>
        </div>

        <div class="filter-block">
          <span class="filter-label">Limiar de queda (sem resposta)</span>
          <select v-model.number="filtros.gapSegundos" class="filter-select" @change="carregarRelatorioAtual">
            <option :value="30">30 segundos</option>
            <option :value="60">1 minuto (padrão)</option>
            <option :value="120">2 minutos</option>
            <option :value="300">5 minutos</option>
          </select>
        </div>

        <div class="filter-block">
          <span class="filter-label">Filtro de hosts</span>
          <label class="inline-check">
            <input type="checkbox" v-model="filtros.somenteOffline" @change="carregarRelatorioAtual" />
            <span>Somente dispositivos offline</span>
          </label>
        </div>
      </div>

      <div class="filter-submit-row">
        <span v-if="periodoExibido" class="period-meta">
          Janela analisada: {{ periodoExibido }}
        </span>
        <button type="button" class="btn btn-primary" :disabled="loading" @click="carregarRelatorioAtual">
          {{ loading ? 'Gerando relatório...' : 'Gerar / Atualizar Relatório' }}
        </button>
      </div>
    </div>

    <div v-if="error" class="error-banner">{{ error }}</div>
    <div v-if="loading" class="loading-box card">Processando dados de telemetria...</div>

    <!-- =============================================================== -->
    <!-- 1. RELATÓRIO DE INFRAESTRUTURA                                  -->
    <!-- =============================================================== -->
    <template v-else-if="activeTab === 'infraestrutura' && infraData">
      <div class="kpi-grid">
        <div class="kpi-card card">
          <span class="kpi-label">TOTAL DE HOSTS</span>
          <strong class="kpi-value">{{ infraData.resumo.total_hosts }}</strong>
          <span class="kpi-sub">
            {{ infraData.resumo.hosts_online }} online · {{ infraData.resumo.hosts_offline }} offline
          </span>
        </div>
        <div class="kpi-card card">
          <span class="kpi-label">ALERTAS NO PERÍODO</span>
          <strong class="kpi-value">{{ infraData.resumo.total_alertas }}</strong>
          <span class="kpi-sub">
            {{ infraData.resumo.alertas_criticos }} críticos · {{ infraData.resumo.alertas_avisos }} avisos
          </span>
        </div>
        <div
          v-for="mKey in infraData.metricas_filtradas.slice(0, 4)"
          :key="mKey"
          class="kpi-card card"
        >
          <span class="kpi-label">MÉDIA {{ metricaTitulo(mKey) }}</span>
          <strong class="kpi-value">{{ formatMetricaValor(mKey, infraData.resumo.medias_globais[mKey]) }}</strong>
          <span class="kpi-sub">Pico: {{ formatMetricaValor(mKey, infraData.resumo.picos_globais[mKey]) }}</span>
        </div>
      </div>

      <div class="panel table-panel">
        <h3 class="section-heading">// TELEMETRIA DETALHADA POR HOST ({{ infraData.hosts.length }})</h3>
        <div v-if="infraData.hosts.length === 0" class="empty-msg">
          Nenhum host corresponde aos filtros selecionados.
        </div>
        <div v-else class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Host / IP</th>
                <th>Setor</th>
                <th>Status</th>
                <th>Hardware</th>
                <th v-for="mKey in infraData.metricas_filtradas" :key="mKey">
                  {{ metricaTitulo(mKey) }} (Méd / Pico)
                </th>
                <th>Alertas</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="h in infraData.hosts" :key="h.id_host">
                <td>
                  <strong>{{ h.nome }}</strong>
                  <div class="cell-sub mono">{{ h.ip }}</div>
                </td>
                <td>{{ h.setor_nome || 'Sem setor' }}</td>
                <td>
                  <span :class="['badge', statusBadge(h.status)]">{{ h.status }}</span>
                </td>
                <td class="mono cell-sm">
                  {{ h.cpu_nucleos }}c · {{ h.ram_total_gb }}GB · {{ h.armazenamento_total_gb }}GB
                </td>
                <td v-for="mKey in infraData.metricas_filtradas" :key="mKey" class="mono">
                  {{ formatMetricaValor(mKey, h.metricas[mKey]?.media) }}
                  <span class="cell-sub">/ {{ formatMetricaValor(mKey, h.metricas[mKey]?.maximo) }}</span>
                </td>
                <td>
                  <span v-if="h.alertas_total === 0" class="cell-sub">0</span>
                  <span v-else class="badge crit">
                    {{ h.alertas_total }} ({{ h.alertas_criticos }} crit)
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="panel table-panel">
        <h3 class="section-heading">// OCORRÊNCIA DE ALERTAS NO PERÍODO ({{ infraData.alertas.length }})</h3>
        <div v-if="infraData.alertas.length === 0" class="empty-msg">
          Nenhuma ocorrência de alerta registrada neste período.
        </div>
        <div v-else class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Data/Hora</th>
                <th>Host</th>
                <th>Setor</th>
                <th>Nível</th>
                <th>Métrica</th>
                <th>Descrição</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="a in infraData.alertas" :key="a.id_alerta">
                <td class="mono cell-sm">{{ formatDate(a.criado_em) }}</td>
                <td>{{ a.host_nome }}</td>
                <td>{{ a.setor_nome || '—' }}</td>
                <td><span :class="['badge', a.nivel === 'critico' ? 'crit' : a.nivel === 'aviso' ? 'warning' : 'info']">{{ a.nivel }}</span></td>
                <td class="mono">{{ metricaTitulo(a.tipo_metrica) }}</td>
                <td>{{ a.descricao }}</td>
                <td><span :class="['badge', a.status === 'ativo' ? 'crit' : 'online']">{{ a.status }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <!-- =============================================================== -->
    <!-- 2. ANÁLISE DE REDE                                              -->
    <!-- =============================================================== -->
    <template v-else-if="activeTab === 'rede' && redeData">
      <div class="kpi-grid">
        <div class="kpi-card card">
          <span class="kpi-label">DOWNLOAD MÉDIO</span>
          <strong class="kpi-value">{{ formatBandwidth(redeData.resumo.download_media_kbps) }}</strong>
          <span class="kpi-sub">Pico: {{ formatBandwidth(redeData.resumo.download_pico_kbps) }}</span>
        </div>
        <div class="kpi-card card">
          <span class="kpi-label">UPLOAD MÉDIO</span>
          <strong class="kpi-value">{{ formatBandwidth(redeData.resumo.upload_media_kbps) }}</strong>
          <span class="kpi-sub">Pico: {{ formatBandwidth(redeData.resumo.upload_pico_kbps) }}</span>
        </div>
        <div class="kpi-card card">
          <span class="kpi-label">QUEDAS DE REDE</span>
          <strong class="kpi-value">{{ redeData.resumo.total_quedas_rede }}</strong>
          <span class="kpi-sub">Interrupções &ge; {{ filtros.gapSegundos }}s</span>
        </div>
        <div class="kpi-card card">
          <span class="kpi-label">DISPOSITIVOS OFFLINE</span>
          <strong class="kpi-value">{{ redeData.resumo.dispositivos_offline }}</strong>
          <span class="kpi-sub">
            De {{ redeData.resumo.total_hosts }} hosts · {{ redeData.resumo.dominios_bloqueados_ativos }} domínios bloqueados
          </span>
        </div>
      </div>

      <!-- Velocidades por host -->
      <div
        v-if="filtros.redeFoco === 'all' || filtros.redeFoco === 'velocidades'"
        class="panel table-panel"
      >
        <h3 class="section-heading">// VELOCIDADES DE UPLOAD / DOWNLOAD POR HOST ({{ redeData.hosts.length }})</h3>
        <div v-if="redeData.hosts.length === 0" class="empty-msg">Nenhum host encontrado.</div>
        <div v-else class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Host / IP</th>
                <th>Setor</th>
                <th>Status</th>
                <th>▼ Download (Méd / Pico)</th>
                <th>▲ Upload (Méd / Pico)</th>
                <th>Quedas</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="h in redeData.hosts" :key="h.id_host">
                <td>
                  <strong>{{ h.nome }}</strong>
                  <div class="cell-sub mono">{{ h.ip }}</div>
                </td>
                <td>{{ h.setor_nome || 'Sem setor' }}</td>
                <td><span :class="['badge', statusBadge(h.status)]">{{ h.status }}</span></td>
                <td class="mono">
                  {{ formatBandwidth(h.download_media_kbps) }}
                  <span class="cell-sub">/ {{ formatBandwidth(h.download_max_kbps) }}</span>
                </td>
                <td class="mono">
                  {{ formatBandwidth(h.upload_media_kbps) }}
                  <span class="cell-sub">/ {{ formatBandwidth(h.upload_max_kbps) }}</span>
                </td>
                <td>
                  <span :class="['badge', h.quedas_detectadas > 0 ? 'warning' : 'online']">
                    {{ h.quedas_detectadas }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Quedas de Rede -->
      <div
        v-if="filtros.redeFoco === 'all' || filtros.redeFoco === 'quedas'"
        class="panel table-panel"
      >
        <h3 class="section-heading">// QUEDAS DE REDE DETECTADAS ({{ redeData.quedas.length }})</h3>
        <div v-if="redeData.quedas.length === 0" class="empty-msg">
          Nenhuma queda de comunicação acima de {{ filtros.gapSegundos }}s registrada neste período.
        </div>
        <div v-else class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Host</th>
                <th>IP</th>
                <th>Setor</th>
                <th>Início da Queda</th>
                <th>Retorno</th>
                <th>Duração</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(q, idx) in redeData.quedas" :key="idx">
                <td><strong>{{ q.host_nome }}</strong></td>
                <td class="mono">{{ q.host_ip }}</td>
                <td>{{ q.setor_nome || 'Sem setor' }}</td>
                <td class="mono cell-sm">{{ formatDate(q.inicio) }}</td>
                <td class="mono cell-sm">{{ formatDate(q.fim) }}</td>
                <td><span class="badge crit">{{ formatDuration(q.duracao_segundos) }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Dispositivos Offline -->
      <div
        v-if="filtros.redeFoco === 'all' || filtros.redeFoco === 'offline'"
        class="panel table-panel"
      >
        <h3 class="section-heading">// DISPOSITIVOS OFFLINE / INATIVOS ({{ redeData.dispositivos_offline.length }})</h3>
        <div v-if="redeData.dispositivos_offline.length === 0" class="empty-msg">
          Todos os dispositivos monitorados estão online no momento.
        </div>
        <div v-else class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Host</th>
                <th>IP</th>
                <th>Setor</th>
                <th>Status</th>
                <th>Última Coleta</th>
                <th>Tempo Sem Resposta</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="h in redeData.dispositivos_offline" :key="h.id_host">
                <td><strong>{{ h.nome }}</strong></td>
                <td class="mono">{{ h.ip }}</td>
                <td>{{ h.setor_nome || 'Sem setor' }}</td>
                <td><span :class="['badge', statusBadge(h.status)]">{{ h.status }}</span></td>
                <td class="mono cell-sm">{{ h.ultima_coleta ? formatDate(h.ultima_coleta) : 'Nunca' }}</td>
                <td class="mono">
                  {{ h.tempo_offline_segundos ? formatDuration(h.tempo_offline_segundos) : 'Sem dados' }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <!-- =============================================================== -->
    <!-- 3. RELATÓRIO DE SETORES                                         -->
    <!-- =============================================================== -->
    <template v-else-if="activeTab === 'setores' && setoresData">
      <div class="kpi-grid">
        <div class="kpi-card card">
          <span class="kpi-label">SETORES ANALISADOS</span>
          <strong class="kpi-value">{{ setoresData.resumo.total_setores }}</strong>
          <span class="kpi-sub">{{ setoresData.resumo.total_hosts }} hosts no total</span>
        </div>
        <div class="kpi-card card">
          <span class="kpi-label">MAIOR TAXA DE INCIDENTES</span>
          <strong class="kpi-value kpi-text">{{ setoresData.resumo.setor_mais_incidentes || 'Nenhum' }}</strong>
          <span class="kpi-sub">{{ setoresData.resumo.total_incidentes }} alertas no período</span>
        </div>
        <div class="kpi-card card">
          <span class="kpi-label">MAIS DISPOSITIVOS OFFLINE</span>
          <strong class="kpi-value kpi-text">{{ setoresData.resumo.setor_mais_offline || 'Nenhum' }}</strong>
          <span class="kpi-sub">{{ setoresData.resumo.total_offline }} hosts offline no total</span>
        </div>
      </div>

      <div class="panel table-panel">
        <h3 class="section-heading">// CONSOLIDADO E TELEMETRIA POR SETOR ({{ setoresData.setores.length }})</h3>
        <div v-if="setoresData.setores.length === 0" class="empty-msg">
          Nenhum setor cadastrado para exibir no relatório.
        </div>
        <div v-else class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Setor / Faixa CIDR</th>
                <th>Hosts (On / Off)</th>
                <th>Incidentes &amp; Taxa</th>
                <th v-for="mKey in setoresData.metricas_filtradas" :key="mKey">
                  {{ metricaTitulo(mKey) }} (Méd / Pico)
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in setoresData.setores" :key="s.id_setor ?? 'sem'">
                <td>
                  <strong>{{ s.nome }}</strong>
                  <div v-if="s.cidr_block" class="cell-sub mono">
                    {{ s.cidr_block }}
                    <span v-if="s.capacidade_hosts">({{ s.total_hosts }}/{{ s.capacidade_hosts }} cap.)</span>
                  </div>
                </td>
                <td class="mono">
                  <strong>{{ s.total_hosts }}</strong>
                  <div class="cell-sub">
                    {{ s.hosts_online }} on · {{ s.hosts_offline }} off
                  </div>
                </td>
                <td>
                  <span :class="['badge', s.total_alertas > 0 ? 'crit' : 'online']">
                    {{ s.total_alertas }} alertas
                  </span>
                  <div class="cell-sub mono">{{ s.taxa_incidentes_por_host }} / host</div>
                </td>
                <td v-for="mKey in setoresData.metricas_filtradas" :key="mKey" class="mono">
                  {{ formatMetricaValor(mKey, s.telemetria[mKey]?.media) }}
                  <span class="cell-sub">/ {{ formatMetricaValor(mKey, s.telemetria[mKey]?.maximo) }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<script>
import SystemController from '../Utils/SystemController';
import SystemModel from '../Utils/SystemModel';

export default {
  name: 'ReportsSection',
  data() {
    return {
      controller: new SystemController(),
      model: new SystemModel(),
      activeTab: 'infraestrutura',
      loading: false,
      error: '',
      setores: [],
      infraData: null,
      redeData: null,
      setoresData: null,
      reportTabs: [
        {
          id: 'infraestrutura',
          code: 'INFRA',
          title: 'Relatório de Infraestrutura',
          desc: 'Hosts, telemetrias, dispositivos offline e ocorrências de alertas.'
        },
        {
          id: 'rede',
          code: 'REDE',
          title: 'Análise de Rede',
          desc: 'Velocidades de upload/download, quedas de rede e hosts offline.'
        },
        {
          id: 'setores',
          code: 'SETORES',
          title: 'Relatório de Setores',
          desc: 'Hosts por setor, ranking de incidentes/offline e telemetria agregada.'
        }
      ],
      periodos: [
        { value: '1h', label: '1h' },
        { value: '6h', label: '6h' },
        { value: '24h', label: '24h' },
        { value: '7d', label: '7 dias' },
        { value: '30d', label: '30 dias' },
        { value: 'custom', label: 'Personalizado' }
      ],
      metricasOpcoes: [
        { key: 'cpu_uso', label: 'CPU' },
        { key: 'ram_uso', label: 'Memória RAM' },
        { key: 'disco_uso', label: 'Disco' },
        { key: 'processos_total', label: 'Processos' },
        { key: 'rede_download', label: 'Download' },
        { key: 'rede_upload', label: 'Upload' }
      ],
      redeFocos: [
        { value: 'all', label: 'Visão Completa' },
        { value: 'velocidades', label: 'Velocidades' },
        { value: 'quedas', label: 'Quedas de Rede' },
        { value: 'offline', label: 'Dispositivos Offline' }
      ],
      filtros: {
        periodo: '24h',
        desde: '',
        ate: '',
        idSetor: '',
        metricas: ['cpu_uso', 'ram_uso', 'disco_uso', 'processos_total', 'rede_download', 'rede_upload'],
        somenteOffline: false,
        gapSegundos: 60,
        redeFoco: 'all',
        ordenarPor: 'incidentes'
      }
    };
  },
  computed: {
    dadosAtuais() {
      if (this.activeTab === 'infraestrutura') return this.infraData;
      if (this.activeTab === 'rede') return this.redeData;
      return this.setoresData;
    },
    periodoExibido() {
      const resumo = this.dadosAtuais?.resumo;
      if (!resumo?.desde || !resumo?.ate) return '';
      return `${this.formatDate(resumo.desde)} até ${this.formatDate(resumo.ate)}`;
    }
  },
  mounted() {
    this.carregarSetores();
    this.carregarRelatorioAtual();
  },
  methods: {
    async carregarSetores() {
      this.setores = await this.controller.getSetores();
    },
    selecionarRelatorio(tabId) {
      this.activeTab = tabId;
      this.carregarRelatorioAtual();
    },
    alterarPeriodo(val) {
      this.filtros.periodo = val;
      if (val !== 'custom') {
        this.carregarRelatorioAtual();
      }
    },
    toggleMetrica(key) {
      const idx = this.filtros.metricas.indexOf(key);
      if (idx >= 0) {
        if (this.filtros.metricas.length > 1) {
          this.filtros.metricas.splice(idx, 1);
          this.carregarRelatorioAtual();
        }
      } else {
        this.filtros.metricas.push(key);
        this.carregarRelatorioAtual();
      }
    },
    async carregarRelatorioAtual() {
      this.loading = true;
      this.error = '';
      try {
        const baseParams = {
          periodo: this.filtros.periodo,
          desde: this.filtros.periodo === 'custom' && this.filtros.desde ? this.filtros.desde : undefined,
          ate: this.filtros.periodo === 'custom' && this.filtros.ate ? this.filtros.ate : undefined,
          id_setor: this.filtros.idSetor || undefined
        };

        if (this.activeTab === 'infraestrutura') {
          this.infraData = await this.controller.getRelatorioInfraestrutura({
            ...baseParams,
            metricas: this.filtros.metricas,
            somente_offline: this.filtros.somenteOffline
          });
        } else if (this.activeTab === 'rede') {
          this.redeData = await this.controller.getRelatorioRede({
            ...baseParams,
            gap_segundos: this.filtros.gapSegundos,
            somente_offline: this.filtros.somenteOffline
          });
        } else {
          this.setoresData = await this.controller.getRelatorioSetores({
            ...baseParams,
            metricas: this.filtros.metricas,
            ordenar_por: this.filtros.ordenarPor
          });
        }
      } catch (err) {
        console.error('Erro ao gerar relatório:', err);
        this.error = `Falha ao gerar relatório: ${err.message}`;
      } finally {
        this.loading = false;
      }
    },
    exportarJson() {
      if (!this.dadosAtuais) return;
      const blob = new Blob([JSON.stringify(this.dadosAtuais, null, 2)], { type: 'application/json' });
      this._baixarArquivo(blob, `insightutil-relatorio-${this.activeTab}-${Date.now()}.json`);
    },
    exportarCsv() {
      if (!this.dadosAtuais) return;
      // OWASP A03: neutraliza CSV Formula Injection (=, +, -, @, tab, cr)
      const esc = (v) => {
        let s = String(v ?? '');
        if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
        return `"${s.replace(/"/g, '""')}"`;
      };
      const row = (cols) => cols.map(esc).join(';');
      const linhas = [];
      if (this.activeTab === 'infraestrutura') {
        const mCols = this.infraData.metricas_filtradas;
        linhas.push(row(['Host', 'IP', 'Setor', 'Status', ...mCols.map(m => `${m}_media`), ...mCols.map(m => `${m}_pico`), 'Alertas']));
        for (const h of this.infraData.hosts) {
          linhas.push(row([
            h.nome,
            h.ip,
            h.setor_nome || 'Sem setor',
            h.status,
            ...mCols.map(m => h.metricas[m]?.media ?? 0),
            ...mCols.map(m => h.metricas[m]?.maximo ?? 0),
            h.alertas_total
          ]));
        }
      } else if (this.activeTab === 'rede') {
        linhas.push(row(['Host', 'IP', 'Setor', 'Status', 'Download_Media_kbps', 'Download_Max_kbps', 'Upload_Media_kbps', 'Upload_Max_kbps', 'Quedas']));
        for (const h of this.redeData.hosts) {
          linhas.push(row([
            h.nome, h.ip, h.setor_nome || 'Sem setor', h.status,
            h.download_media_kbps, h.download_max_kbps, h.upload_media_kbps, h.upload_max_kbps, h.quedas_detectadas
          ]));
        }
      } else {
        const mCols = this.setoresData.metricas_filtradas;
        linhas.push(row(['Setor', 'CIDR', 'Hosts', 'Online', 'Offline', 'Alertas', 'Taxa_Incidentes', ...mCols.map(m => `${m}_media`)]));
        for (const s of this.setoresData.setores) {
          linhas.push(row([
            s.nome, s.cidr_block || '', s.total_hosts, s.hosts_online, s.hosts_offline,
            s.total_alertas, s.taxa_incidentes_por_host, ...mCols.map(m => s.telemetria[m]?.media ?? 0)
          ]));
        }
      }
      const blob = new Blob(['\uFEFF' + linhas.join('\n')], { type: 'text/csv;charset=utf-8;' });
      this._baixarArquivo(blob, `insightutil-relatorio-${this.activeTab}-${Date.now()}.csv`);
    },
    _baixarArquivo(blob, filename) {
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    },
    metricaTitulo(key) {
      const map = {
        cpu_uso: 'CPU',
        ram_uso: 'RAM',
        disco_uso: 'Disco',
        processos_total: 'Processos',
        rede_download: 'Download',
        rede_upload: 'Upload'
      };
      return map[key] || key;
    },
    formatMetricaValor(key, val) {
      const n = Number(val) || 0;
      if (key === 'rede_download' || key === 'rede_upload') {
        return this.formatBandwidth(n);
      }
      if (key === 'processos_total') {
        return `${Math.round(n)}`;
      }
      return `${n.toFixed(1)}%`;
    },
    formatBandwidth(kbps) {
      return this.model.formatBandwidth(kbps);
    },
    statusBadge(st) {
      if (st === 'online') return 'online';
      if (st === 'warning') return 'warning';
      return 'crit';
    },
    formatDate(iso) {
      if (!iso) return '—';
      return new Date(iso).toLocaleString('pt-BR');
    },
    formatDuration(sec) {
      const s = Math.max(Math.floor(sec || 0), 0);
      if (s < 60) return `${s}s`;
      const m = Math.floor(s / 60);
      const remS = s % 60;
      if (m < 60) return `${m}min ${remS}s`;
      const h = Math.floor(m / 60);
      return `${h}h ${m % 60}min`;
    }
  }
};
</script>

<style scoped>
.reports-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-20);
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

.export-actions {
  display: flex;
  gap: var(--space-8);
}

.report-tabs {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-12);
}

.report-tab {
  text-align: left;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-16);
}

.report-tab.active {
  background-color: var(--lime-bg);
  border-color: var(--lime-border);
}

.tab-code {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: var(--fw-bold);
  color: var(--lime-400);
}

.tab-title {
  font-size: var(--fs-card-title);
  color: var(--text-primary);
}

.tab-desc {
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.filters-panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-14);
}

.filter-row {
  display: flex;
  align-items: flex-end;
  gap: var(--space-16);
  flex-wrap: wrap;
}

.filter-block {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.custom-dates {
  flex-direction: row;
  gap: var(--space-10);
  flex-wrap: wrap;
}

.filter-label {
  display: block;
  font-family: var(--font-mono);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: var(--ls-wide);
  color: var(--text-secondary);
}

.filter-select,
.filter-input {
  padding: var(--space-6) var(--space-10);
  background-color: var(--bg-code);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-control);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: var(--fs-code);
  outline: none;
}

.filter-select:focus,
.filter-input:focus {
  border-color: var(--lime-border);
}

.metrics-toggle-group {
  display: flex;
  gap: var(--space-6);
  flex-wrap: wrap;
}

.metric-chip {
  font-family: var(--font-mono);
  font-size: var(--fs-badge);
  padding: var(--space-4) var(--space-10);
  border-radius: var(--radius-chip);
  border: 1px solid var(--border-subtle);
  background-color: var(--bg-chip);
  color: var(--text-secondary);
  cursor: pointer;
}

.metric-chip.active {
  background-color: var(--lime-bg-active);
  border-color: var(--lime-border);
  color: var(--lime-400);
  font-weight: var(--fw-bold);
}

.inline-check {
  display: inline-flex;
  align-items: center;
  gap: var(--space-8);
  cursor: pointer;
  font-size: var(--fs-body);
  color: var(--text-description);
  padding: var(--space-6) 0;
}

.filter-submit-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
  padding-top: var(--space-10);
  border-top: 1px solid var(--border-subtle);
}

.period-meta {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  color: var(--text-muted);
}

.error-banner {
  padding: var(--space-12) var(--space-16);
  border-radius: var(--radius-control);
  background-color: var(--crit-bg);
  border: 1px solid var(--crit-border);
  color: var(--crit-text);
}

.loading-box {
  text-align: center;
  padding: var(--space-32);
  color: var(--text-secondary);
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-12);
}

.kpi-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-16);
}

.kpi-label {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-label);
  color: var(--text-muted);
  text-transform: uppercase;
}

.kpi-value {
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.kpi-value.kpi-text {
  font-size: 17px;
  color: var(--lime-400);
}

.kpi-sub {
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.table-panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-14);
}

.empty-msg {
  padding: var(--space-20);
  text-align: center;
  color: var(--text-secondary);
}

.table-scroll {
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.data-table th {
  text-align: left;
  font-family: var(--font-mono);
  font-size: 11px;
  text-transform: uppercase;
  color: var(--text-muted);
  padding: var(--space-10) var(--space-12);
  border-bottom: 1px solid var(--border-card);
  white-space: nowrap;
}

.data-table td {
  padding: var(--space-10) var(--space-12);
  border-bottom: 1px solid var(--border-subtle);
  color: var(--text-primary);
  vertical-align: middle;
}

.data-table tbody tr:hover {
  background-color: var(--bg-card-hover);
}

.mono {
  font-family: var(--font-mono);
}

.cell-sub {
  font-size: 11.5px;
  color: var(--text-secondary);
}

.cell-sm {
  font-size: 12px;
  white-space: nowrap;
}
</style>
