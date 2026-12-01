<template>
  <div class="login-page">
    <div class="login-window">
      <div class="login-topbar">
        <div class="window-dots" aria-hidden="true">
          <span class="window-dot close"></span>
          <span class="window-dot minimize"></span>
          <span class="window-dot maximize"></span>
        </div>
        <span class="login-topbar-meta">auth://insightutil</span>
      </div>

      <div class="login-card">
        <div class="login-header">
          <span class="eyebrow">// AUTENTICAÇÃO</span>
          <div class="logo">
            <span class="logo-bracket">[m]</span>
            <span class="logo-text">InsightUtil</span><span class="cursor-blink">_</span>
          </div>
          <p class="login-subtitle">Acesse o painel de monitoramento</p>
        </div>

        <form class="login-form" @submit.prevent="handleSubmit">
          <div class="form-group">
            <label for="email">E-mail</label>
            <input
              id="email"
              v-model="email"
              type="email"
              required
              autocomplete="email"
              placeholder="seu@email.com"
              :disabled="loading"
            />
          </div>

          <div class="form-group">
            <label for="senha">Senha</label>
            <input
              id="senha"
              v-model="senha"
              type="password"
              required
              autocomplete="current-password"
              placeholder="••••••••"
              :disabled="loading"
            />
          </div>

          <div v-if="errorMessage" class="error-banner">
            <span class="error-tag">[CRÍTICO] Autenticação</span>
            <span>{{ errorMessage }}</span>
          </div>

          <button type="submit" class="btn btn-primary login-button" :disabled="loading">
            <svg v-if="loading" class="spin" width="14" height="14" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M21 12a9 9 0 1 1-6.219-8.56" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>
            </svg>
            {{ loading ? 'Entrando...' : 'Entrar' }}
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import auth from '../Utils/auth';

export default {
  name: 'Login',
  data() {
    return {
      email: '',
      senha: '',
      errorMessage: '',
      loading: false,
    };
  },
  methods: {
    async handleSubmit() {
      this.errorMessage = '';
      this.loading = true;
      try {
        await auth.login(this.email, this.senha);
        this.$router.push('/');
      } catch (err) {
        this.errorMessage = err.message || 'Falha ao autenticar';
      } finally {
        this.loading = false;
      }
    },
  },
};
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-body);
  padding: var(--space-24);
}

.login-window {
  width: 100%;
  max-width: 400px;
  background-color: var(--bg-window);
  border: 1px solid var(--border-card);
  border-radius: var(--radius-card);
  overflow: hidden;
}

.login-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-10) var(--space-16);
  background-color: var(--bg-topbar);
  border-bottom: 1px solid var(--border-subtle);
}

.login-topbar-meta {
  font-family: var(--font-mono);
  font-size: var(--fs-topbar-meta);
  color: var(--text-muted);
}

.login-card {
  padding: var(--space-28) var(--space-24);
  background-color: var(--bg-card);
}

.login-header {
  margin-bottom: var(--space-24);
}

.logo {
  display: flex;
  align-items: center;
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-value);
  font-weight: var(--fw-bold);
  letter-spacing: var(--ls-tight);
  color: var(--text-primary);
  margin-bottom: var(--space-6);
}

.logo-bracket {
  color: var(--lime-400);
  margin-right: var(--space-8);
}

.logo-text {
  color: var(--text-primary);
}

.login-subtitle {
  font-family: var(--font-sans);
  color: var(--text-secondary);
  font-size: var(--fs-body);
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-16);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.form-group label {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-label);
  font-weight: var(--fw-regular);
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: var(--ls-wide);
}

.form-group input {
  padding: var(--space-10) var(--space-12);
  border-radius: var(--radius-control);
  border: 1px solid var(--border-subtle);
  background-color: var(--bg-code);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: var(--fs-code);
  outline: none;
  transition: border-color var(--transition-fast);
}

.form-group input:focus {
  border-color: var(--lime-border);
}

.error-banner {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-12) var(--space-14);
  border-radius: var(--radius-control);
  background-color: var(--crit-bg);
  border: 1px solid var(--crit-border);
  color: var(--text-description);
  font-family: var(--font-sans);
  font-size: var(--fs-body);
}

.error-tag {
  font-family: var(--font-mono);
  font-size: var(--fs-severity-tag);
  font-weight: var(--fw-bold);
  color: var(--crit-text);
}

.login-button {
  width: 100%;
  padding: var(--space-10) var(--space-14);
}
</style>
