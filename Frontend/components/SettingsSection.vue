<template>
  <div>
    <div class="mb-6">
      <h1 class="text-3xl font-bold text-gray-900">Configurações</h1>
      <p class="text-gray-600">Configurações do sistema e preferências</p>
    </div>

    <div class="space-y-6">
      <div class="bg-white p-6 rounded-lg shadow">
        <h3 class="text-lg font-semibold mb-4">Notificações</h3>
        <div class="space-y-3">
          <label class="flex items-center">
            <input type="checkbox" class="mr-3" checked>
            <span>Alertas por email</span>
          </label>
          <label class="flex items-center">
            <input type="checkbox" class="mr-3" checked>
            <span>Notificações push</span>
          </label>
          <label class="flex items-center">
            <input type="checkbox" class="mr-3">
            <span>Relatórios automáticos</span>
          </label>
        </div>
      </div>

      <div class="bg-white p-6 rounded-lg shadow">
        <h3 class="text-lg font-semibold mb-4">Limites de Alerta</h3>
        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-gray-700">CPU (%)</label>
            <input type="number" class="mt-1 block w-full border-gray-300 rounded-md shadow-sm" value="80">
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700">RAM (%)</label>
            <input type="number" class="mt-1 block w-full border-gray-300 rounded-md shadow-sm" value="90">
          </div>
        </div>
      </div>

      <div class="bg-white p-6 rounded-lg shadow">
        <h3 class="text-lg font-semibold mb-4">Integrações</h3>
        <p class="text-gray-600 mb-4">Configure integrações com outros sistemas</p>
        <button class="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
          Configurar Integrações
        </button>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'SettingsSection'
}
</script>

<style scoped>
/* Scoped styles if needed */
</style>