<template>
  <div class="dashboard">
    <TopBar />
    
    <div class="dashboard-layout">
      <Sidebar 
        :activeSection="activeSection"
        @section-change="handleSectionChange"
      />
      
      <main class="dashboard-content">
        <div class="container">
          <component :is="currentComponent"></component>
        </div>
      </main>
    </div>
  </div>
</template>

<script>
import TopBar from '../Components/TopBar.vue';
import Sidebar from '../Components/Sidebar.vue';
import MonitoringSection from '../Components/MonitoringSection.vue';
import TopologySection from '../Components/TopologySection.vue';
import ReportsSection from '../Components/ReportsSection.vue';
import AlertsSection from '../Components/AlertsSection.vue';
import SettingsSection from '../Components/SettingsSection.vue';

export default {
  name: 'Dashboard',
  components: {
    TopBar,
    Sidebar,
    MonitoringSection,
    TopologySection,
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
      const components = {
        'monitoring': 'MonitoringSection',
        'topology': 'TopologySection',
        'reports': 'ReportsSection',
        'alerts': 'AlertsSection',
        'settings': 'SettingsSection'
      };
      return components[this.activeSection] || 'MonitoringSection';
    }
  },
  methods: {
    handleSectionChange(section) {
      this.activeSection = section;
    }
  }
}
</script>

<style scoped>
.dashboard {
  min-height: 100vh;
  background-color: var(--color-bg-dark);
}

.dashboard-layout {
  display: flex;
}

.dashboard-content {
  flex: 1;
  margin-left: 256px;
  padding: 2rem 1.5rem;
  min-height: calc(100vh - 4rem);
  transition: margin-left 0.3s ease;
}

@media (max-width: 1024px) {
  .dashboard-content {
    margin-left: 0;
  }
}
</style>
