<template>
  <div class="oracle-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// MÓDULO ORÁCULO · VISÃO GLOBAL (PRÉ-LANÇAMENTO)</span>
        <h2 class="section-title">Painel Oráculo de Instâncias</h2>
        <p class="section-description">
          Acompanhe todas as instâncias instaladas e conectadas na plataforma, seus responsáveis e os hosts ativos em tempo real.
        </p>
      </div>
      <div class="header-actions">
        <button type="button" class="btn btn-primary btn-sm" :disabled="loading" @click="carregarDados">
          {{ loading ? 'Atualizando...' : 'Atualizar Agora' }}
        </button>
      </div>
    </div>

    <div class="privacy-notice">
      <strong>Aviso de Governança &amp; LGPD:</strong>
      Este módulo é exclusivo do perfil <code>oraculo</code> durante a fase de pré-lançamento/validação no Render.
      Para o lançamento oficial, basta definir <code>ENABLE_ORACLE_MODE=false</code> no ambiente para desativar completamente a visão entre organizações.
    </div>

    <div v-if="error" class="error-box">{{ error }}</div>

    <!-- KPIs Globais -->
    <div v-if="dados" class="kpi-grid">
      <div class="kpi-card card">
        <span class="kpi-label">INSTÂNCIAS / ORGANIZAÇÕES</span>
        <strong class="kpi-value">{{ dados.resumo.total_instancias }}</strong>
        <span class="kpi-sub">{{ dados.resumo.instancias_conectadas }} conectada(s) agora</span>
      </div>
      <div class="kpi-card card">
        <span class="kpi-label">HOSTS MONITORADOS (GLOBAL)</span>
        <strong class="kpi-value">{{ dados.resumo.total_hosts }}</strong>
        <span class="kpi-sub">
          {{ dados.resumo.hosts_online }} online · {{ dados.resumo.hosts_warning }} inativos · {{ dados.resumo.hosts_offline }} offline
        </span>
      </div>
      <div class="kpi-card card">
        <span class="kpi-label">USUÁRIOS CADASTRADOS</span>
        <strong class="kpi-value">{{ dados.resumo.total_usuarios }}</strong>
        <span class="kpi-sub">Soma de todas as instâncias</span>
      </div>
      <div class="kpi-card card">
        <span class="kpi-label">ALERTAS ATIVOS GLOBAIS</span>
        <strong class="kpi-value">{{ dados.resumo.alertas_ativos_global }}</strong>
        <span class="kpi-sub">Incidentes abertos no momento</span>
      </div>
    </div>

    <!-- Lista de Instâncias Conectadas -->
    <div v-if="dados" class="panel">
      <h3 class="section-heading">// INSTÂNCIAS INSTALADAS E CONECTADAS ({{ dados.instancias.length }})</h3>
      <div v-if="dados.instancias.length === 0" class="empty-msg">
        Nenhuma organização/instância registrada ainda.
      </div>
      <div v-else class="instances-list">
        <div v-for="inst in dados.instancias" :key="inst.id_org" class="instance-card card">
          <div class="inst-top">
            <div>
              <div class="inst-title-row">
                <strong class="inst-name">{{ inst.nome }}</strong>
                <span :class="['badge', inst.conectada ? 'online' : 'info']">
                  {{ inst.conectada ? 'CONECTADA' : 'AGUARDANDO AGENTES' }}
                </span>
                <span class="badge med">{{ inst.origem_instalacao }} · v{{ inst.versao_app }}</span>
              </div>
              <div class="inst-meta">
                Responsável: <strong>{{ inst.responsavel_nome }}</strong> ({{ inst.responsavel_email }}) ·
                Slug: <code>{{ inst.slug }}</code>
                <span v-if="inst.enrollment_key_prefix"> · Chave: <code>{{ inst.enrollment_key_prefix }}</code></span>
              </div>
            </div>

            <div class="inst-stats">
              <span class="stat-pill">{{ inst.total_usuarios }} usuários</span>
              <span class="stat-pill">{{ inst.total_setores }} setores</span>
              <span class="stat-pill accent">{{ inst.hosts_online }}/{{ inst.total_hosts }} hosts online</span>
              <span :class="['stat-pill', { danger: inst.alertas_ativos > 0 }]">{{ inst.alertas_ativos }} alertas</span>
            </div>
          </div>

          <div v-if="inst.hosts.length > 0" class="inst-hosts">
            <div v-for="h in inst.hosts" :key="h.id_host" class="mini-host">
              <span :class="['dot', h.status]"></span>
              <strong>{{ h.nome }}</strong>
              <span class="mono">{{ h.ip }}</span>
              <span class="so">{{ h.sistema_operacional }}</span>
              <span :class="['badge', h.status === 'online' ? 'online' : h.status === 'warning' ? 'warning' : 'crit']">
                {{ h.status }}
              </span>
            </div>
          </div>
          <div v-else class="empty-mini">
            Nenhum host conectado a esta instância ainda.
          </div>
        </div>
      </div>
    </div>

    <!-- Trilha de Auditoria Global (OWASP A09) -->
    <div class="panel">
      <div class="audit-header-row">
        <h3 class="section-heading">
          // TRILHA DE AUDITORIA DE SEGURANÇA ({{ auditTotal }} EVENTO{{ auditTotal === 1 ? '' : 'S' }})
        </h3>
        <span v-if="auditTotal > 0" class="audit-range-label">
          Exibindo {{ auditRangeStart }}–{{ auditRangeEnd }} de {{ auditTotal }} · Página {{ auditPage }} de {{ auditTotalPages }}
        </span>
      </div>
      <div v-if="auditoria.length === 0" class="empty-msg">Nenhum evento de auditoria registrado.</div>
      <template v-else>
        <div class="table-scroll">
          <table class="audit-table">
            <thead>
              <tr>
                <th>Data/Hora</th>
                <th>Ação</th>
                <th>Usuário</th>
                <th>Detalhes</th>
                <th>IP Origem</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="log in auditoria" :key="log.id_log">
                <td class="mono">{{ formatDate(log.criado_em) }}</td>
                <td><span class="badge info">{{ log.acao }}</span></td>
                <td>{{ log.usuario_email || 'Sistema' }}</td>
                <td>{{ log.detalhes || '—' }}</td>
                <td class="mono">{{ log.ip_origem || '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="auditTotalPages > 1" class="pagination-bar">
          <button
            type="button"
            class="btn btn-secondary btn-sm"
            :disabled="auditPage <= 1 || loadingAudit"
            @click="irParaPaginaAuditoria(auditPage - 1)"
          >
            &laquo; Anterior
          </button>

          <div class="pagination-pages">
            <button
              v-for="p in auditVisiblePages"
              :key="p"
              type="button"
              :class="['btn', 'btn-sm', p === auditPage ? 'btn-primary' : 'btn-secondary']"
              :disabled="loadingAudit"
              @click="irParaPaginaAuditoria(p)"
            >
              {{ p }}
            </button>
          </div>

          <button
            type="button"
            class="btn btn-secondary btn-sm"
            :disabled="auditPage >= auditTotalPages || loadingAudit"
            @click="irParaPaginaAuditoria(auditPage + 1)"
          >
            Próxima &raquo;
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<script>
import SystemController from '../Utils/SystemController';

export default {
  name: 'OracleSection',
  data() {
    return {
      controller: new SystemController(),
      loading: false,
      error: '',
      dados: null,
      auditoria: [],
      auditPage: 1,
      auditPageSize: 20,
      auditTotal: 0,
      auditTotalPages: 1,
      loadingAudit: false,
      timer: null,
    };
  },
  computed: {
    auditRangeStart() {
      if (this.auditTotal === 0) return 0;
      return (this.auditPage - 1) * this.auditPageSize + 1;
    },
    auditRangeEnd() {
      return Math.min(this.auditPage * this.auditPageSize, this.auditTotal);
    },
    auditVisiblePages() {
      const total = this.auditTotalPages;
      const cur = this.auditPage;
      const start = Math.max(1, cur - 2);
      const end = Math.min(total, start + 4);
      const adjStart = Math.max(1, end - 4);
      const pages = [];
      for (let i = adjStart; i <= end; i += 1) pages.push(i);
      return pages;
    },
  },
  mounted() {
    this.carregarDados();
    this.timer = setInterval(() => this.carregarDados(), 8000);
  },
  beforeUnmount() {
    if (this.timer) clearInterval(this.timer);
  },
  methods: {
    _aplicarRespostaAuditoria(resp) {
      if (Array.isArray(resp)) {
        this.auditTotal = resp.length;
        this.auditTotalPages = Math.max(Math.ceil(resp.length / this.auditPageSize), 1);
        this.auditPage = Math.min(this.auditPage, this.auditTotalPages);
        const start = (this.auditPage - 1) * this.auditPageSize;
        this.auditoria = resp.slice(start, start + this.auditPageSize);
      } else if (resp && Array.isArray(resp.items)) {
        this.auditoria = resp.items;
        this.auditTotal = Number(resp.total) || 0;
        this.auditPage = Number(resp.page) || 1;
        this.auditTotalPages = Math.max(Number(resp.total_pages) || 1, 1);
      } else {
        this.auditoria = [];
        this.auditTotal = 0;
        this.auditTotalPages = 1;
      }
    },
    async carregarDados() {
      this.loading = true;
      this.error = '';
      try {
        const [instancias, logs] = await Promise.all([
          this.controller.getOraculoInstancias(),
          this.controller.getOraculoAuditoria(this.auditPage, this.auditPageSize),
        ]);
        this.dados = instancias;
        this._aplicarRespostaAuditoria(logs);
      } catch (err) {
        this.error = `Falha ao carregar visão Oráculo: ${err.message}`;
      } finally {
        this.loading = false;
      }
    },
    async irParaPaginaAuditoria(pagina) {
      const alvo = Math.max(1, Math.min(pagina, this.auditTotalPages));
      if (alvo === this.auditPage) return;
      this.loadingAudit = true;
      try {
        const logs = await this.controller.getOraculoAuditoria(alvo, this.auditPageSize);
        this._aplicarRespostaAuditoria(logs);
      } catch (err) {
        this.error = `Falha ao paginar auditoria: ${err.message}`;
      } finally {
        this.loadingAudit = false;
      }
    },
    formatDate(iso) {
      if (!iso) return '—';
      return new Date(iso).toLocaleString('pt-BR');
    },
  },
};
</script>

<style scoped>
.oracle-section {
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

.privacy-notice {
  padding: var(--space-12) var(--space-16);
  border-radius: var(--radius-control);
  background-color: var(--high-bg);
  border: 1px solid var(--high-border);
  color: var(--text-description);
  font-size: 13px;
  line-height: 1.5;
}

.error-box {
  padding: var(--space-12) var(--space-14);
  border-radius: var(--radius-control);
  background-color: var(--crit-bg);
  border: 1px solid var(--crit-border);
  color: var(--crit-text);
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: var(--space-12);
}

.kpi-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  padding: var(--space-16);
}

.kpi-label {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-label);
  color: var(--text-secondary);
}

.kpi-value {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-value);
  color: var(--lime-400);
}

.kpi-sub {
  font-size: var(--fs-kpi-sub);
  color: var(--text-muted);
}

.instances-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-12);
  margin-top: var(--space-14);
}

.instance-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-12);
  padding: var(--space-16);
}

.inst-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-12);
  flex-wrap: wrap;
}

.inst-title-row {
  display: flex;
  align-items: center;
  gap: var(--space-8);
  flex-wrap: wrap;
  margin-bottom: var(--space-6);
}

.inst-name {
  font-family: var(--font-mono);
  font-size: var(--fs-card-title);
  color: var(--text-primary);
}

.inst-meta {
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.inst-stats {
  display: flex;
  gap: var(--space-6);
  flex-wrap: wrap;
}

.stat-pill {
  font-family: var(--font-mono);
  font-size: 11px;
  padding: 3px 8px;
  border-radius: var(--radius-chip);
  background-color: var(--bg-chip);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
}

.stat-pill.accent {
  border-color: var(--lime-border);
  color: var(--lime-400);
}

.stat-pill.danger {
  border-color: var(--crit-border);
  color: var(--crit-text);
}

.inst-hosts {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  padding-top: var(--space-10);
  border-top: 1px solid var(--border-subtle);
}

.mini-host {
  display: flex;
  align-items: center;
  gap: var(--space-10);
  flex-wrap: wrap;
  font-size: 12.5px;
  padding: var(--space-6) var(--space-10);
  border-radius: var(--radius-chip);
  background-color: var(--bg-panel);
}

.mini-host .so {
  color: var(--text-muted);
  margin-right: auto;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.dot.online { background-color: var(--lime-400); }
.dot.warning { background-color: var(--high-text); }
.dot.offline { background-color: var(--crit-text); }

.empty-mini, .empty-msg {
  font-size: var(--fs-kpi-sub);
  color: var(--text-muted);
  padding: var(--space-10) 0;
}

.table-scroll {
  overflow-x: auto;
  margin-top: var(--space-12);
}

.audit-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.audit-table th, .audit-table td {
  text-align: left;
  padding: var(--space-8) var(--space-10);
  border-bottom: 1px solid var(--border-subtle);
}

.audit-table th {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-muted);
  text-transform: uppercase;
}

.mono {
  font-family: var(--font-mono);
}

.audit-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
}

.audit-range-label {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--text-muted);
}

.pagination-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
  margin-top: var(--space-16);
  padding-top: var(--space-12);
  border-top: 1px solid var(--border-subtle);
}

.pagination-pages {
  display: flex;
  gap: var(--space-6);
  flex-wrap: wrap;
}
</style>
