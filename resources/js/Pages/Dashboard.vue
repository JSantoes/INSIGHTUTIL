<template>
  <div class="dashboard">
    <TopBar
      :alertsVersion="alertsVersion"
      @open-alert="handleOpenAlert"
      @open-all-alerts="handleOpenAllAlerts"
      @alerts-updated="handleAlertsUpdated"
    />
    
    <div class="dashboard-layout">
      <Sidebar 
        :activeSection="activeSection"
        @section-change="handleSectionChange"
      />
      
      <main class="dashboard-content">
        <component
          :is="currentComponent"
          :focusedAlertId="focusedAlertId"
          :alertsVersion="alertsVersion"
          @alerts-updated="handleAlertsUpdated"
          @clear-focused-alert="focusedAlertId = null"
        ></component>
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
import OracleSection from '../Components/OracleSection.vue';

export default {
  name: 'Dashboard',
  components: {
    TopBar,
    Sidebar,
    MonitoringSection,
    TopologySection,
    ReportsSection,
    AlertsSection,
    SettingsSection,
    OracleSection
  },
  data() {
    return {
      activeSection: 'monitoring',
      focusedAlertId: null,
      alertsVersion: 0
    };
  },
  computed: {
    currentComponent() {
      const components = {
        'monitoring': 'MonitoringSection',
        'topology': 'TopologySection',
        'reports': 'ReportsSection',
        'alerts': 'AlertsSection',
        'settings': 'SettingsSection',
        'oracle': 'OracleSection'
      };
      return components[this.activeSection] || 'MonitoringSection';
    }
  },
  methods: {
    handleSectionChange(section) {
      if (section !== 'alerts') {
        this.focusedAlertId = null;
      }
      this.activeSection = section;
    },
    handleOpenAlert(idAlerta) {
      this.focusedAlertId = idAlerta;
      this.activeSection = 'alerts';
      this.alertsVersion += 1;
    },
    handleOpenAllAlerts() {
      this.focusedAlertId = null;
      this.activeSection = 'alerts';
    },
    handleAlertsUpdated() {
      this.alertsVersion += 1;
    }
  }
};
</script>

<style scoped>
.dashboard {
  min-height: 100vh;
  background-color: var(--bg-body);
}

.dashboard-layout {
  max-width: var(--container-max-w);
  margin: 0 auto;
  padding: var(--space-32) var(--space-28) var(--space-56);
  display: grid;
  grid-template-columns: var(--sidebar-width) 1fr;
  gap: var(--space-38);
  align-items: start;
}

.dashboard-content {
  min-width: 0;
}

@media (max-width: 920px) {
  .dashboard-layout {
    grid-template-columns: 1fr;
    gap: var(--space-24);
  }
}

@media (max-width: 540px) {
  .dashboard-layout {
    padding: var(--space-20) var(--space-16) var(--space-32);
  }
}
</style>
