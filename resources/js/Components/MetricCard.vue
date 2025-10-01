<template>
  <div class="metric-card card">
    <div class="metric-header">
      <div class="metric-icon" :class="iconClass">
        <svg v-if="icon === 'cpu'" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="4" y="4" width="16" height="16" rx="2" stroke="currentColor" stroke-width="2"/>
          <rect x="9" y="9" width="6" height="6" stroke="currentColor" stroke-width="2"/>
          <path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 15h3M1 9h3M1 15h3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>
        
        <svg v-else-if="icon === 'memory'" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M6 19v-3M10 19v-3M14 19v-3M18 19v-3M8 11v2M12 11v2M16 11v2M4 15h16a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        
        <svg v-else-if="icon === 'process'" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 2v6m0 0V2m0 6l4-4m-4 4L8 4M12 22v-6m0 0v6m0-6l4 4m-4-4l-4 4M2 12h6m0 0H2m6 0l-4-4m4 4l-4 4M22 12h-6m0 0h6m-6 0l4-4m-4 4l4 4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>
        
        <svg v-else-if="icon === 'network'" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </div>
      
      <span class="metric-title">{{ title }}</span>
    </div>
    
    <div class="metric-content">
      <div class="metric-value-container">
        <span class="metric-value">{{ formattedValue }}</span>
        <span class="metric-unit">{{ unit }}</span>
      </div>
      
      <div v-if="trend !== null" class="metric-trend" :class="trendClass">
        <svg v-if="trend > 0" width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M18 15l-6-6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M6 9l6 6 6-6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        <span>{{ Math.abs(trend).toFixed(1) }}%</span>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'MetricCard',
  props: {
    title: {
      type: String,
      required: true
    },
    value: {
      type: Number,
      required: true
    },
    unit: {
      type: String,
      default: ''
    },
    icon: {
      type: String,
      default: 'cpu'
    },
    trend: {
      type: Number,
      default: null
    }
  },
  computed: {
    formattedValue() {
      return this.value.toFixed(1);
    },
    iconClass() {
      return `icon-${this.icon}`;
    },
    trendClass() {
      return this.trend > 0 ? 'trend-up' : 'trend-down';
    }
  }
}
</script>

<style scoped>
.metric-card {
  padding: 1.5rem;
  transition: transform 0.2s ease;
}

.metric-card:hover {
  transform: translateY(-2px);
}

.metric-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.metric-icon {
  width: 48px;
  height: 48px;
  border-radius: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
}

.metric-title {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
  font-weight: 500;
}

.metric-content {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
}

.metric-value-container {
  display: flex;
  align-items: baseline;
  gap: 0.25rem;
}

.metric-value {
  font-size: 2rem;
  font-weight: 700;
  line-height: 1;
}

.metric-unit {
  font-size: 1rem;
  color: var(--color-text-secondary);
}

.metric-trend {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  padding: 0.25rem 0.5rem;
  border-radius: 0.25rem;
}

.trend-up {
  color: var(--color-success);
  background-color: rgba(16, 185, 129, 0.1);
}

.trend-down {
  color: var(--color-danger);
  background-color: rgba(239, 68, 68, 0.1);
}
</style>
