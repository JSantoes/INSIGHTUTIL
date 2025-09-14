<template>
  <div>
    <div class="mb-6">
      <h1 class="text-3xl font-bold text-gray-900">Relatórios</h1>
      <p class="text-gray-600">Relatórios históricos e análises de performance</p>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      <div class="bg-white p-6 rounded-lg shadow">
        <h3 class="text-lg font-semibold mb-4">Relatório de Uso</h3>
        <p class="text-gray-600">Análise detalhada do uso de recursos ao longo do tempo.</p>
        <button class="mt-4 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
          Gerar Relatório
        </button>
      </div>

      <div class="bg-white p-6 rounded-lg shadow">
        <h3 class="text-lg font-semibold mb-4">Relatório de Alertas</h3>
        <p class="text-gray-600">Histórico de alertas e incidentes registrados.</p>
        <button class="mt-4 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
          Gerar Relatório
        </button>
      </div>

      <div class="bg-white p-6 rounded-lg shadow">
        <h3 class="text-lg font-semibold mb-4">Relatório de Performance</h3>
        <p class="text-gray-600">Métricas de performance e disponibilidade.</p>
        <button class="mt-4 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
          Gerar Relatório
        </button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ReportsSection'
}
</script>

<style scoped>
/* Scoped styles if needed */
</style>