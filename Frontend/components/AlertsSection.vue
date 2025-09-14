<template>
  <div>
    <div class="mb-6">
      <h1 class="text-3xl font-bold text-gray-900">Alertas</h1>
      <p class="text-gray-600">Gerenciamento de notificações e alertas do sistema</p>
    </div>

    <div class="space-y-4">
      <div class="bg-yellow-50 border border-yellow-200 p-4 rounded-lg">
        <div class="flex items-center">
          <svg class="h-5 w-5 text-yellow-600 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
          </svg>
          <div>
            <h3 class="font-medium text-yellow-800">Alto uso de CPU no Servidor Principal</h3>
            <p class="text-yellow-700">CPU em 85% por mais de 10 minutos</p>
          </div>
        </div>
      </div>

      <div class="bg-red-50 border border-red-200 p-4 rounded-lg">
        <div class="flex items-center">
          <svg class="h-5 w-5 text-red-600 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
          </svg>
          <div>
            <h3 class="font-medium text-red-800">Dispositivo offline</h3>
            <p class="text-red-700">Roteador Edge não responde há 5 minutos</p>
          </div>
        </div>
      </div>

      <div class="bg-blue-50 border border-blue-200 p-4 rounded-lg">
        <div class="flex items-center">
          <svg class="h-5 w-5 text-blue-600 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
          </svg>
          <div>
            <h3 class="font-medium text-blue-800">Manutenção programada</h3>
            <p class="text-blue-700">Atualização de firmware agendada para amanhã</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AlertsSection'
}
</script>

<style scoped>
/* Scoped styles if needed */
</style>