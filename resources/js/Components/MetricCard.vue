<template>
  <div class="metric-card card">
    <div class="metric-header">
      <span class="metric-title">{{ title }}</span>
      <div class="metric-icon" :class="iconClass">
        <svg v-if="icon === 'cpu'" width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="4" y="4" width="16" height="16" rx="2" stroke="currentColor" stroke-width="2.4"/>
          <rect x="9" y="9" width="6" height="6" stroke="currentColor" stroke-width="2.4"/>
          <path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 15h3M1 9h3M1 15h3" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>
        </svg>
        
        <svg v-else-if="icon === 'memory'" width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M6 19v-3M10 19v-3M14 19v-3M18 19v-3M8 11v2M12 11v2M16 11v2M4 15h16a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2z" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        
        <svg v-else-if="icon === 'process'" width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 2v6m0 0V2m0 6l4-4m-4 4L8 4M12 22v-6m0 0v6m0-6l4 4m-4-4l-4 4M2 12h6m0 0H2m6 0l-4-4m4 4l-4 4M22 12h-6m0 0h6m-6 0l4-4m-4 4l4 4" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>
        </svg>
        
        <svg v-else-if="icon === 'network'" width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </div>
    </div>
    
    <div class="metric-content">
      <div class="metric-value-container">
        <span :class="['metric-value', { muted: isUnavailable }]">{{ formattedValue }}</span>
        <span v-if="unit && !isUnavailable" class="metric-unit">{{ unit }}</span>
      </div>
      
      <div v-if="trend !== null" class="metric-trend badge" :class="trendClass">
        <svg v-if="trend > 0" width="12" height="12" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M18 15l-6-6-6 6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        <svg v-else width="12" height="12" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M6 9l6 6 6-6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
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
      type: [Number, String],
      default: null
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
    },
    decimals: {
      type: Number,
      default: null
    }
  },
  computed: {
    isUnavailable() {
      return this.value === null || this.value === undefined || this.value === '' || this.value === '—';
    },
    formattedValue() {
      if (this.isUnavailable) return '—';
      const num = Number(this.value) || 0;
      if (this.decimals !== null) {
        return num.toFixed(this.decimals);
      }
      if (!this.unit && Number.isInteger(num)) {
        return String(num);
      }
      return num.toFixed(1);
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
  background-color: var(--bg-card);
  border: 1px solid var(--border-card);
  border-radius: var(--radius-card);
  padding: var(--space-18) var(--space-20);
  display: flex;
  flex-direction: column;
  gap: var(--space-8);
  transition: border-color var(--transition-fast), background-color var(--transition-fast);
}

.metric-card:hover {
  border-color: var(--border-card-hover);
}

.metric-value.muted {
  color: var(--text-muted);
}

.metric-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-8);
}

.metric-title {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-label);
  font-weight: var(--fw-regular);
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: var(--ls-wide);
}

.metric-icon {
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.metric-content {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-8);
}

.metric-value-container {
  display: flex;
  align-items: baseline;
  gap: var(--space-4);
}

.metric-value {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-value);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-tight);
  line-height: var(--lh-tight);
}

.metric-unit {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  font-weight: var(--fw-regular);
  color: var(--text-secondary);
}

.metric-sub {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-sub);
  font-weight: var(--fw-regular);
  color: var(--text-muted);
}

.metric-trend {
  display: inline-flex;
  align-items: center;
  gap: var(--space-4);
}

.trend-up {
  background-color: var(--lime-bg);
  border-color: var(--lime-border);
  color: var(--lime-400);
}

.trend-down {
  background-color: var(--crit-bg);
  border-color: var(--crit-border);
  color: var(--crit-text);
}
</style>
