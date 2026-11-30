<template>
  <header class="top-bar">
    <div class="top-bar-content">
      <div class="top-bar-left">
        <div class="logo">
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect x="3" y="3" width="18" height="18" rx="2" stroke="currentColor" stroke-width="2"/>
            <path d="M9 9L15 15M15 9L9 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
          <span class="logo-text">InsightUtil</span>
        </div>
      </div>

      <div class="top-bar-right">
        <div class="status-indicator">
          <span class="status-dot"></span>
          <span class="status-text">Sistema Online</span>
        </div>
        
        <button class="icon-button" @click="toggleNotifications">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M13.73 21a2 2 0 0 1-3.46 0" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          <span v-if="notificationCount > 0" class="notification-badge">{{ notificationCount }}</span>
        </button>

        <div class="user-menu">
          <div class="user-info" v-if="userName || userPapel">
            <span class="user-name">{{ userName }}</span>
            <span class="user-role">{{ userPapel }}</span>
          </div>
          <div class="user-avatar">
            <span>{{ userInitials }}</span>
          </div>
          <button class="btn btn-secondary logout-button" @click="handleLogout">
            Sair
          </button>
        </div>
      </div>
    </div>
  </header>
</template>

<script>
import auth from '../Utils/auth';

export default {
  name: 'TopBar',
  data() {
    return {
      notificationCount: 3,
      userName: auth.getUserNome() || 'Usuário',
      userPapel: auth.getUserPapel() || ''
    }
  },
  computed: {
    userInitials() {
      const parts = (this.userName || 'U').trim().split(/\s+/);
      if (parts.length >= 2) {
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
      }
      return (this.userName || 'U').slice(0, 2).toUpperCase();
    }
  },
  methods: {
    toggleNotifications() {
      console.log('Toggle notifications');
    },
    async handleLogout() {
      await auth.logout();
      this.$router.push('/login');
    }
  }
}
</script>

<style scoped>
.top-bar {
  background-color: var(--color-bg-card);
  border-bottom: 1px solid var(--color-border);
  height: 4rem;
  position: sticky;
  top: 0;
  z-index: 50;
}

.top-bar-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
  padding: 0 1.5rem;
}

.top-bar-left {
  display: flex;
  align-items: center;
}

.logo {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  color: var(--color-primary);
}

.logo-text {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text-primary);
}

.top-bar-right {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: var(--color-success);
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.status-text {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.icon-button {
  position: relative;
  background: transparent;
  border: none;
  color: var(--color-text-secondary);
  cursor: pointer;
  padding: 0.5rem;
  border-radius: 0.375rem;
  transition: all 0.2s ease;
}

.icon-button:hover {
  background-color: var(--color-bg-hover);
  color: var(--color-text-primary);
}

.notification-badge {
  position: absolute;
  top: 0.25rem;
  right: 0.25rem;
  background-color: var(--color-danger);
  color: white;
  font-size: 0.75rem;
  font-weight: 600;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.user-menu {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.user-info {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.2;
}

.user-name {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--color-text-primary);
}

.user-role {
  font-size: 0.75rem;
  color: var(--color-text-secondary);
  text-transform: uppercase;
}

.user-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--color-primary), var(--color-secondary));
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 0.875rem;
}

.logout-button {
  padding: 0.375rem 0.75rem;
  font-size: 0.8125rem;
}
</style>
