<script>
import TopBar from './components/TopBar.vue'
import DashboardSidebar from './components/DashboardSidebar.vue'
import MonitoringSection from './components/MonitoringSection.vue'
import ReportsSection from './components/ReportsSection.vue'
import AlertsSection from './components/AlertsSection.vue'
import SettingsSection from './components/SettingsSection.vue'

export default {
  name: 'Dashboard',
  components: {
    TopBar,
    DashboardSidebar,
    MonitoringSection,
    ReportsSection,
    AlertsSection,
    SettingsSection
  },
  data() {
    return {
      activeSection: 'monitoring'
    }
  },
  computed: {
    currentComponent() {
      switch (this.activeSection) {
        case 'monitoring':
          return 'MonitoringSection'
        case 'reports':
          return 'ReportsSection'
        case 'alerts':
          return 'AlertsSection'
        case 'settings':
          return 'SettingsSection'
        default:
          return 'MonitoringSection'
      }
    }
  },
  methods: {
    setActiveSection(section) {
      this.activeSection = section
    }
  }
}
</script>

<style scoped>
/* Add any scoped styles if needed */
</style>

<template>
  <div class="min-h-screen bg-gray-100">
    <TopBar />
    <div class="flex">
      <DashboardSidebar
        :activeSection="activeSection"
        @section-change="setActiveSection"
      />
      <main class="flex-1 p-6 ml-64 min-h-[calc(100vh-4rem)]">
        <div class="max-w-7xl mx-auto">
          <component :is="currentComponent" />
        </div>
      </main>
    </div>
  </div>
</template>

