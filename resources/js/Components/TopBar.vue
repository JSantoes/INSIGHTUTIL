<template>
  <header class="top-bar">
    <div class="top-bar-content">
      <div class="top-bar-left">
        <div class="window-dots" aria-hidden="true">
          <span class="window-dot close"></span>
          <span class="window-dot minimize"></span>
          <span class="window-dot maximize"></span>
        </div>

        <div class="logo">
          <span class="logo-bracket">[m]</span>
          <span class="logo-text">InsightUtil</span><span class="cursor-blink">_</span>
        </div>

        <div class="topbar-meta">
          <span class="meta-sep">|</span>
          <span class="status-indicator">
            <span class="status-dot-glow"></span>
            <span class="status-text">Sistema Online</span>
          </span>
          <template v-if="userName || userPapel">
            <span class="meta-sep">|</span>
            <span class="meta-user">{{ userName }}</span>
            <span v-if="userPapel" class="meta-role">[{{ userPapel }}]</span>
          </template>
        </div>
      </div>

      <div class="top-bar-right">
        <button class="icon-button" @click="toggleNotifications" title="Notificações">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M13.73 21a2 2 0 0 1-3.46 0" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          <span v-if="notificationCount > 0" class="notification-badge">{{ notificationCount }}</span>
        </button>

        <div class="user-menu">
          <div class="chip-group">
            <span class="chip active user-chip" :title="userName">
              {{ userInitials }}
            </span>
          </div>
          <button class="btn btn-primary logout-button" @click="handleLogout">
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
  background-color: var(--bg-topbar);
  border-bottom: 1px solid var(--border-subtle);
  height: var(--topbar-height);
  position: sticky;
  top: 0;
  z-index: 50;
}

.top-bar-content {
  max-width: var(--container-max-w);
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
  padding: 0 var(--space-28);
}

.top-bar-left {
  display: flex;
  align-items: center;
  gap: var(--space-14);
}

.logo {
  display: inline-flex;
  align-items: center;
  font-family: var(--font-mono);
  font-size: var(--fs-brand);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
}

.logo-bracket {
  color: var(--lime-400);
  margin-right: var(--space-6);
}

.logo-text {
  color: var(--text-primary);
}

.topbar-meta {
  display: inline-flex;
  align-items: center;
  gap: var(--space-10);
  font-family: var(--font-mono);
  font-size: var(--fs-topbar-meta);
  font-weight: var(--fw-regular);
  color: var(--text-muted);
}

.meta-sep {
  color: var(--border-card);
}

.status-indicator {
  display: inline-flex;
  align-items: center;
  gap: var(--space-6);
}

.status-text {
  color: var(--text-secondary);
}

.meta-user {
  color: var(--text-secondary);
}

.meta-role {
  color: var(--lime-400);
  text-transform: uppercase;
}

.top-bar-right {
  display: flex;
  align-items: center;
  gap: var(--space-12);
}

.icon-button {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-card);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  cursor: pointer;
  padding: var(--space-6) var(--space-8);
  border-radius: var(--radius-control);
  transition: color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast);
}

.icon-button:hover {
  background-color: var(--bg-card-hover);
  border-color: var(--border-card-hover);
  color: var(--text-primary);
}

.notification-badge {
  font-family: var(--font-mono);
  font-size: var(--fs-badge);
  font-weight: var(--fw-bold);
  background-color: var(--crit-bg);
  border: 1px solid var(--crit-border);
  color: var(--crit-text);
  border-radius: var(--radius-chip);
  padding: 0 var(--space-4);
  margin-left: var(--space-6);
  line-height: 1.4;
}

.user-menu {
  display: flex;
  align-items: center;
  gap: var(--space-10);
}

.user-chip {
  cursor: default;
}

.logout-button {
  padding: var(--space-6) var(--space-14);
}

@media (max-width: 540px) {
  .top-bar-content {
    padding: 0 var(--space-16);
  }

  .topbar-meta {
    display: none;
  }
}
</style>
