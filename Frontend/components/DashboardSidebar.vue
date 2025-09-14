<template>
  <aside class="fixed left-0 top-0 h-full w-64 bg-white border-r border-gray-200 z-40">
    <div class="p-6">
      <div class="flex items-center gap-3 mb-8">
        <div class="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
          <svg class="h-5 w-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"></path>
          </svg>
        </div>
        <div>
          <h2 class="font-semibold text-gray-900">InsightUTIL</h2>
          <p class="text-xs text-gray-500">Network Monitor</p>
        </div>
      </div>

      <nav class="space-y-2">
        <button
          v-for="item in menuItems"
          :key="item.id"
          :class="[
            'w-full flex items-center gap-3 h-12 px-3 text-left rounded-lg transition-colors',
            activeSection === item.id
              ? 'bg-blue-50 text-blue-600 border border-blue-200'
              : 'text-gray-700 hover:bg-gray-100'
          ]"
          @click="$emit('section-change', item.id)"
        >
          <component :is="item.icon" class="h-5 w-5" />
          <div>
            <div class="font-medium">{{ item.label }}</div>
            <div class="text-xs text-gray-500">{{ item.description }}</div>
          </div>
        </button>
      </nav>

      <div class="absolute bottom-6 left-6 right-6">
        <button class="w-full flex items-center gap-3 h-12 px-3 text-left text-gray-700 hover:bg-red-50 hover:text-red-600 rounded-lg">
          <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"></path>
          </svg>
          <span>Logout</span>
        </button>
      </div>
    </div>
  </aside>
</template>

<script>
import MonitorIcon from './icons/MonitorIcon.vue'
import BarChartIcon from './icons/BarChartIcon.vue'
import AlertIcon from './icons/AlertIcon.vue'
import SettingsIcon from './icons/SettingsIcon.vue'

export default {
  name: 'DashboardSidebar',
  components: {
    MonitorIcon,
    BarChartIcon,
    AlertIcon,
    SettingsIcon
  },
  props: {
    activeSection: {
      type: String,
      default: 'monitoring'
    }
  },
  data() {
    return {
      menuItems: [
        {
          id: 'monitoring',
          label: 'Monitoramento',
          icon: 'MonitorIcon',
          description: 'Tempo Real'
        },
        {
          id: 'reports',
          label: 'Relatórios',
          icon: 'BarChartIcon',
          description: 'Históricos'
        },
        {
          id: 'alerts',
          label: 'Alertas',
          icon: 'AlertIcon',
          description: 'Notificações'
        },
        {
          id: 'settings',
          label: 'Configurações',
          icon: 'SettingsIcon',
          description: 'Sistema'
        }
      ]
    }
  }
}
</script>

<style scoped>
/* Scoped styles if needed */
</style>