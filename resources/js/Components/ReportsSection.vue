<template>
  <div class="reports-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// EXPORTAÇÃO E AUDITORIA</span>
        <h2 class="section-title">Relatórios</h2>
        <p class="section-description">Visualize e gere relatórios do sistema.</p>
      </div>
      
      <button class="btn btn-primary">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        Gerar Relatório
      </button>
    </div>

    <div class="reports-grid">
      <div v-for="report in reports" :key="report.id" class="report-card card">
        <div class="report-header">
          <h3 class="report-title">{{ report.title }}</h3>
          <span :class="['badge', report.status]">{{ report.statusText }}</span>
        </div>
        
        <p class="report-description">{{ report.description }}</p>
        
        <div class="report-meta">
          <span class="report-date">{{ report.date }}</span>
          <button class="btn btn-secondary btn-sm">Visualizar</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ReportsSection',
  data() {
    return {
      reports: [
        {
          id: 1,
          title: 'Relatório Semanal de CPU',
          description: 'Análise detalhada do uso de CPU na última semana.',
          date: '01 Out 2025',
          status: 'completed',
          statusText: 'Completo'
        },
        {
          id: 2,
          title: 'Relatório Mensal de Memória',
          description: 'Uso de memória RAM durante o último mês.',
          date: '28 Set 2025',
          status: 'completed',
          statusText: 'Completo'
        },
        {
          id: 3,
          title: 'Análise de Rede',
          description: 'Tráfego de rede e estatísticas de conexão.',
          date: 'Em progresso',
          status: 'processing',
          statusText: 'Processando'
        }
      ]
    }
  }
}
</script>

<style scoped>
.reports-section {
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

.reports-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: var(--space-14);
}

.report-card {
  padding: var(--space-18) var(--space-20);
  display: flex;
  flex-direction: column;
  gap: var(--space-14);
}

.report-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-10);
}

.report-title {
  font-family: var(--font-sans);
  font-size: var(--fs-card-title);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.report-description {
  font-family: var(--font-sans);
  font-size: var(--fs-body);
  font-weight: var(--fw-regular);
  color: var(--text-description);
}

.report-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: var(--space-12);
  border-top: 1px solid var(--border-subtle);
  margin-top: auto;
}

.report-date {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  color: var(--text-muted);
}
</style>
