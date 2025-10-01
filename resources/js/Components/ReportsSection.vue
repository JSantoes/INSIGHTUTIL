<template>
  <div class="reports-section">
    <div class="section-header">
      <div>
        <h2 class="section-title">Relatórios</h2>
        <p class="section-description">Visualize e gere relatórios do sistema.</p>
      </div>
      
      <button class="btn btn-primary">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        Gerar Relatório
      </button>
    </div>

    <div class="reports-grid">
      <div v-for="report in reports" :key="report.id" class="report-card card">
        <div class="report-header">
          <h3 class="report-title">{{ report.title }}</h3>
          <span :class="['report-badge', report.status]">{{ report.statusText }}</span>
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

.btn-sm {
  padding: 0.5rem 1rem;
  font-size: 0.875rem;
}

.reports-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 1.5rem;
}

.report-card {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.report-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.report-title {
  font-size: 1.125rem;
  font-weight: 600;
}

.report-badge {
  padding: 0.25rem 0.75rem;
  border-radius: 0.25rem;
  font-size: 0.75rem;
  font-weight: 600;
}

.report-badge.completed {
  background-color: rgba(16, 185, 129, 0.1);
  color: var(--color-success);
}

.report-badge.processing {
  background-color: rgba(245, 158, 11, 0.1);
  color: var(--color-warning);
}

.report-description {
  color: var(--color-text-secondary);
  font-size: 0.9375rem;
}

.report-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 1rem;
  border-top: 1px solid var(--color-border);
}

.report-date {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}
</style>
