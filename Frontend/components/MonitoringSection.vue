<template>
  <div>
    <div class="mb-6">
      <h1 class="text-3xl font-bold text-gray-900">Monitoramento</h1>
      <p class="text-gray-600">Monitoramento em tempo real dos dispositivos da rede</p>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
      <div class="bg-white p-6 rounded-lg shadow">
        <div class="flex items-center">
          <div class="p-2 bg-green-100 rounded-lg">
            <svg class="h-6 w-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-600">Dispositivos Online</p>
            <p class="text-2xl font-bold text-gray-900">{{ onlineDevices }}</p>
          </div>
        </div>
      </div>

      <div class="bg-white p-6 rounded-lg shadow">
        <div class="flex items-center">
          <div class="p-2 bg-yellow-100 rounded-lg">
            <svg class="h-6 w-6 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-600">Alertas Ativos</p>
            <p class="text-2xl font-bold text-gray-900">{{ activeAlerts }}</p>
          </div>
        </div>
      </div>

      <div class="bg-white p-6 rounded-lg shadow">
        <div class="flex items-center">
          <div class="p-2 bg-blue-100 rounded-lg">
            <svg class="h-6 w-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-600">Uso Médio CPU</p>
            <p class="text-2xl font-bold text-gray-900">{{ averageCpu }}%</p>
          </div>
        </div>
      </div>

      <div class="bg-white p-6 rounded-lg shadow">
        <div class="flex items-center">
          <div class="p-2 bg-purple-100 rounded-lg">
            <svg class="h-6 w-6 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-600">Uso Médio RAM</p>
            <p class="text-2xl font-bold text-gray-900">{{ averageRam }}%</p>
          </div>
        </div>
      </div>
    </div>

    <div class="bg-white p-6 rounded-lg shadow">
      <h2 class="text-xl font-semibold mb-4">Dispositivos</h2>
      <div class="space-y-4">
        <div v-for="device in devices" :key="device.id" class="border rounded-lg p-4">
          <div class="flex items-center justify-between">
            <div>
              <h3 class="font-medium">{{ device.name }}</h3>
              <p class="text-sm text-gray-600">Status: {{ device.status }}</p>
            </div>
            <div class="text-right">
              <p class="text-sm">CPU: {{ device.cpu }}%</p>
              <p class="text-sm">RAM: {{ device.ram }}%</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'MonitoringSection',
  data() {
    return {
      onlineDevices: 8,
      activeAlerts: 3,
      averageCpu: 45,
      averageRam: 62,
      devices: [
        { id: 1, name: 'Servidor Principal', status: 'Online', cpu: 35, ram: 45 },
        { id: 2, name: 'Estação de Trabalho 1', status: 'Online', cpu: 28, ram: 38 },
        { id: 3, name: 'Roteador Edge', status: 'Aviso', cpu: 72, ram: 68 }
      ]
    }
  }
}
</script>

<style scoped>
/* Scoped styles if needed */
</style>