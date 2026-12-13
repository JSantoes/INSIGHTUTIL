<template>
  <div class="alerts-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// MONITORAMENTO DE EVENTOS</span>
        <h2 class="section-title">Alertas</h2>
        <p class="section-description">Gerencie e resolva os alertas gerados em tempo real pela telemetria dos hosts.</p>
      </div>

      <div class="alert-stats">
        <span class="badge critical">{{ criticalCount }} Críticos</span>
        <span class="badge warning">{{ warningCount }} Avisos</span>
        <span class="badge info">{{ infoCount }} Info</span>
      </div>
    </div>

    <!-- Banner de foco quando aberto a partir de uma notificação específica -->
    <div v-if="focusedAlertId" class="focused-banner">
      <span>Exibindo alerta específico <strong>#{{ focusedAlertId }}</strong> selecionado nas notificações.</span>
      <button type="button" class="btn btn-secondary btn-sm" @click="mostrarTodosAlertas">
        Mostrar todos os alertas
      </button>
    </div>

    <!-- Barra de filtros -->
    <div class="filters-bar card">
      <div class="filter-group">
        <div class="chip-group">
          <button
            v-for="st in statusOptions"
            :key="st.value"
            type="button"
            :class="['chip', { active: filtroStatus === st.value }]"
            @click="alterarFiltroStatus(st.value)"
          >
            {{ st.label }}
          </button>
        </div>

        <select v-model="filtroNivel" class="filter-select" @change="carregarAlertas">
          <option value="">Todos os níveis</option>
          <option value="critico">Crítico</option>
          <option value="aviso">Aviso</option>
          <option value="info">Info</option>
        </select>

        <select v-model="filtroSetor" class="filter-select" @change="carregarAlertas">
          <option value="">Todos os setores</option>
          <option v-for="s in setores" :key="s.id_setor" :value="s.id_setor">
            {{ s.nome }}
          </option>
        </select>
      </div>

      <div class="filter-actions">
        <button type="button" class="btn btn-secondary btn-sm" @click="marcarTodosLidos">
          Marcar todos como lidos
        </button>
        <button type="button" class="btn btn-primary btn-sm" :disabled="loading" @click="carregarAlertas">
          {{ loading ? 'Atualizando...' : 'Atualizar' }}
        </button>
      </div>
    </div>

    <div class="alerts-panel panel">
      <div class="alerts-panel-header">
        <div class="alerts-panel-title-wrap">
          <span class="status-dot-glow"></span>
          <span class="alerts-panel-title">EVENTOS • {{ alertasExibidos.length }} REGISTROS</span>
        </div>
      </div>

      <div v-if="loading" class="empty-state">
        Carregando alertas...
      </div>

      <div v-else-if="alertasExibidos.length === 0" class="empty-state">
        Nenhum alerta encontrado para os filtros selecionados.
      </div>

      <div v-else class="alerts-list">
        <div
          v-for="alerta in alertasExibidos"
          :key="alerta.id_alerta"
          :class="[
            'alert-item',
            alerta.nivel,
            {
              focused: focusedAlertId === alerta.id_alerta,
              resolved: alerta.status !== 'ativo'
            }
          ]"
        >
          <div class="alert-content">
            <div class="alert-meta-row">
              <div class="alert-tags">
                <span class="alert-severity-tag">
                  [{{ nivelLabel(alerta.nivel) }}] {{ metricaLabel(alerta.tipo_metrica) }}
                </span>
                <span :class="['badge', statusBadgeClass(alerta.status)]">
                  {{ alerta.status }}
                </span>
                <span v-if="!alerta.lido && alerta.status === 'ativo'" class="badge low">
                  NOVO
                </span>
              </div>
              <span class="alert-time">{{ formatDateTime(alerta.criado_em) }}</span>
            </div>

            <h3 class="alert-title">
              {{ alerta.host_nome }}
              <span class="host-ip-tag">{{ alerta.host_ip }}</span>
              <span v-if="alerta.setor_nome" class="setor-tag">{{ alerta.setor_nome }}</span>
            </h3>

            <p class="alert-description">
              {{ alerta.descricao }}
              <span v-if="alerta.valor_disparo !== null && alerta.valor_disparo !== undefined" class="valor-tag">
                Valor: {{ Number(alerta.valor_disparo).toFixed(1) }}
              </span>
            </p>
          </div>

          <div class="alert-actions">
            <button
              v-if="alerta.status === 'ativo'"
              type="button"
              class="btn btn-success btn-sm"
              @click="alterarStatus(alerta, 'resolvido')"
            >
              Resolver
            </button>
            <button
              v-if="alerta.status === 'ativo'"
              type="button"
              class="btn btn-secondary btn-sm"
              @click="alterarStatus(alerta, 'ignorado')"
            >
              Ignorar
            </button>
            <button
              v-if="alerta.status !== 'ativo'"
              type="button"
              class="btn btn-secondary btn-sm"
              @click="alterarStatus(alerta, 'ativo')"
            >
              Reativar
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import SystemController from '../Utils/SystemController';

export default {
  name: 'AlertsSection',
  props: {
    focusedAlertId: {
      type: Number,
      default: null
    },
    alertsVersion: {
      type: Number,
      default: 0
    }
  },
  data() {
    return {
      controller: new SystemController(),
      loading: true,
      alertas: [],
      setores: [],
      filtroStatus: 'ativo',
      filtroNivel: '',
      filtroSetor: '',
      statusOptions: [
        { value: 'ativo', label: 'Ativos' },
        { value: 'resolvido', label: 'Resolvidos' },
        { value: 'ignorado', label: 'Ignorados' },
        { value: '', label: 'Todos' }
      ]
    };
  },
  computed: {
    alertasExibidos() {
      if (this.focusedAlertId) {
        const encontrado = this.alertas.filter(a => a.id_alerta === this.focusedAlertId);
        if (encontrado.length > 0) return encontrado;
      }
      return this.alertas;
    },
    criticalCount() {
      return this.alertas.filter(a => a.nivel === 'critico').length;
    },
    warningCount() {
      return this.alertas.filter(a => a.nivel === 'aviso').length;
    },
    infoCount() {
      return this.alertas.filter(a => a.nivel === 'info').length;
    }
  },
  watch: {
    focusedAlertId(novoId) {
      if (novoId) {
        this.filtroStatus = '';
        this.filtroNivel = '';
        this.filtroSetor = '';
        this.carregarAlertas();
      }
    },
    alertsVersion() {
      this.carregarAlertas();
    }
  },
  mounted() {
    if (this.focusedAlertId) {
      this.filtroStatus = '';
    }
    this.carregarSetores();
    this.carregarAlertas();
  },
  methods: {
    async carregarSetores() {
      this.setores = await this.controller.getSetores();
    },
    async carregarAlertas() {
      this.loading = true;
      try {
        this.alertas = await this.controller.getAlertas({
          status: this.filtroStatus || undefined,
          nivel: this.filtroNivel || undefined,
          id_setor: this.filtroSetor || undefined,
          limit: 200
        });
      } catch (err) {
        console.error('Erro ao carregar alertas:', err);
        this.alertas = [];
      } finally {
        this.loading = false;
      }
    },
    alterarFiltroStatus(status) {
      this.filtroStatus = status;
      this.$emit('clear-focused-alert');
      this.carregarAlertas();
    },
    mostrarTodosAlertas() {
      this.$emit('clear-focused-alert');
      this.filtroStatus = '';
      this.carregarAlertas();
    },
    async alterarStatus(alerta, novoStatus) {
      try {
        await this.controller.atualizarStatusAlerta(alerta.id_alerta, novoStatus);
        await this.carregarAlertas();
        this.$emit('alerts-updated');
      } catch (err) {
        alert('Erro ao atualizar alerta: ' + err.message);
      }
    },
    async marcarTodosLidos() {
      try {
        await this.controller.marcarTodosAlertasLidos();
        await this.carregarAlertas();
        this.$emit('alerts-updated');
      } catch (err) {
        alert('Erro ao marcar alertas: ' + err.message);
      }
    },
    nivelLabel(nivel) {
      if (nivel === 'critico') return 'CRÍTICO';
      if (nivel === 'aviso') return 'AVISO';
      return 'INFO';
    },
    statusBadgeClass(status) {
      if (status === 'ativo') return 'crit';
      if (status === 'resolvido') return 'online';
      return 'info';
    },
    metricaLabel(tipo) {
      const map = {
        cpu_uso: 'CPU',
        ram_uso: 'Memória RAM',
        disco_uso: 'Disco',
        rede_download: 'Download',
        rede_upload: 'Upload',
        processos_total: 'Processos'
      };
      return map[tipo] || tipo;
    },
    formatDateTime(iso) {
      if (!iso) return '';
      return new Date(iso).toLocaleString('pt-BR');
    }
  }
};
</script>

<style scoped>
.alerts-section {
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

.alert-stats {
  display: flex;
  gap: var(--space-8);
  flex-wrap: wrap;
}

.focused-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  padding: var(--space-12) var(--space-16);
  border-radius: var(--radius-control);
  background-color: var(--lime-bg);
  border: 1px solid var(--lime-border);
  color: var(--text-primary);
  font-size: var(--fs-body);
}

.filters-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
  padding: var(--space-12) var(--space-16);
}

.filter-group,
.filter-actions {
  display: flex;
  align-items: center;
  gap: var(--space-10);
  flex-wrap: wrap;
}

.filter-select {
  padding: var(--space-6) var(--space-10);
  background-color: var(--bg-code);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-control);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: var(--fs-code);
  outline: none;
}

.filter-select:focus {
  border-color: var(--lime-border);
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

.empty-state {
  padding: var(--space-32) var(--space-16);
  text-align: center;
  color: var(--text-secondary);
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

.alert-item.critico {
  background-color: var(--crit-bg);
  border-color: var(--crit-border);
}

.alert-item.aviso {
  background-color: var(--high-bg);
  border-color: var(--high-border);
}

.alert-item.info {
  background-color: var(--med-bg);
  border-color: var(--med-border);
}

.alert-item.resolved {
  opacity: 0.72;
}

.alert-item.focused {
  box-shadow: 0 0 0 2px var(--lime-400);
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
  flex-wrap: wrap;
}

.alert-tags {
  display: inline-flex;
  align-items: center;
  gap: var(--space-8);
  flex-wrap: wrap;
}

.alert-severity-tag {
  font-family: var(--font-mono);
  font-size: var(--fs-severity-tag);
  font-weight: var(--fw-bold);
}

.alert-item.critico .alert-severity-tag { color: var(--crit-text); }
.alert-item.aviso .alert-severity-tag { color: var(--high-text); }
.alert-item.info .alert-severity-tag { color: var(--med-text); }

.alert-time {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.alert-title {
  display: flex;
  align-items: center;
  gap: var(--space-8);
  flex-wrap: wrap;
  font-family: var(--font-sans);
  font-size: var(--fs-card-title);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.host-ip-tag {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  font-weight: var(--fw-regular);
  color: var(--text-secondary);
}

.setor-tag {
  font-family: var(--font-mono);
  font-size: 11px;
  padding: 2px 7px;
  border-radius: var(--radius-chip);
  background-color: var(--bg-chip);
  border: 1px solid var(--border-subtle);
  color: var(--lime-400);
}

.alert-description {
  font-size: var(--fs-body);
  color: var(--text-description);
}

.valor-tag {
  margin-left: var(--space-8);
  font-family: var(--font-mono);
  font-size: var(--fs-code);
  color: var(--text-primary);
}

.alert-actions {
  display: flex;
  gap: var(--space-6);
  flex-shrink: 0;
  flex-wrap: wrap;
}
</style>
