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
          <span class="eyebrow">// {{ mode === 'login' ? 'AUTENTICAÇÃO' : 'NOVA INSTÂNCIA & CONTA ADMIN' }}</span>
          <div class="logo">
            <span class="logo-text">InsightUtil</span><span class="cursor-blink">_</span>
          </div>
          <p class="login-subtitle">
            {{
              mode === 'login'
                ? 'Acesse o painel de monitoramento em tempo real'
                : 'Crie sua conta administradora e vincule agentes sob sua tutela'
            }}
          </p>
        </div>

        <div class="mode-switch chip-group">
          <button
            type="button"
            :class="['chip', { active: mode === 'login' }]"
            @click="switchMode('login')"
          >
            Entrar
          </button>
          <button
            type="button"
            :class="['chip', { active: mode === 'signup' }]"
            @click="switchMode('signup')"
          >
            Criar Conta Admin
          </button>
        </div>

        <!-- FORMULÁRIO DE LOGIN -->
        <form v-if="mode === 'login'" class="login-form" @submit.prevent="handleLogin">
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
            <svg v-if="loading" class="spin" width="14" height="14" viewBox="0 0 24 24" fill="none">
              <path d="M21 12a9 9 0 1 1-6.219-8.56" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>
            </svg>
            {{ loading ? 'Entrando...' : 'Entrar' }}
          </button>
        </form>

        <!-- FORMULÁRIO DE CADASTRO DE NOVA INSTÂNCIA / ADMIN + LGPD -->
        <form v-else class="login-form" @submit.prevent="handleSignup">
          <div class="form-group">
            <label for="org-nome">Nome da Organização / Instância</label>
            <input
              id="org-nome"
              v-model="signup.nome_organizacao"
              type="text"
              required
              placeholder="Ex.: Laboratório UnDF / Minha Rede"
              :disabled="loading"
            />
          </div>

          <div class="form-group">
            <label for="adm-nome">Seu Nome (Administrador)</label>
            <input
              id="adm-nome"
              v-model="signup.nome"
              type="text"
              required
              placeholder="Nome completo"
              :disabled="loading"
            />
          </div>

          <div class="form-group">
            <label for="adm-email">E-mail</label>
            <input
              id="adm-email"
              v-model="signup.email"
              type="email"
              required
              autocomplete="email"
              placeholder="admin@empresa.com"
              :disabled="loading"
            />
          </div>

          <div class="form-group">
            <label for="adm-senha">Senha forte (mín. 8 caracteres, letras e números)</label>
            <input
              id="adm-senha"
              v-model="signup.senha"
              type="password"
              required
              minlength="8"
              autocomplete="new-password"
              placeholder="••••••••"
              :disabled="loading"
            />
          </div>

          <label class="lgpd-check">
            <input type="checkbox" v-model="signup.consentimento_lgpd" :disabled="loading" />
            <span>
              Concordo com os Termos de Uso e a Política de Privacidade (LGPD — Lei nº 13.709/2018),
              ciente de que apenas telemetria técnica de hardware/rede é coletada.
            </span>
          </label>

          <button type="button" class="link-btn" @click="togglePolitica">
            {{ mostrarPolitica ? 'Ocultar Política de Privacidade (LGPD)' : 'Ler Política de Privacidade e Direitos LGPD' }}
          </button>

          <div v-if="mostrarPolitica && politica" class="policy-box">
            <strong>LGPD v{{ politica.versao_termos }}</strong>
            <p v-for="(item, i) in politica.dados_coletados.dados_nao_coletados" :key="'n'+i">• {{ item }}</p>
            <p v-for="(item, i) in politica.bases_legais.slice(0, 2)" :key="'b'+i">• {{ item }}</p>
            <p>Retenção: telemetria ({{ politica.retencao.metricas_telemetria_dias }}d) · auditoria ({{ politica.retencao.logs_auditoria_dias }}d).</p>
          </div>

          <div v-if="errorMessage" class="error-banner">
            <span class="error-tag">[ERRO] Cadastro</span>
            <span>{{ errorMessage }}</span>
          </div>

          <button type="submit" class="btn btn-primary login-button" :disabled="loading">
            {{ loading ? 'Criando instância...' : 'Criar Conta Admin e Acessar' }}
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import auth from '../Utils/auth';
import SystemController from '../Utils/SystemController';

export default {
  name: 'Login',
  data() {
    return {
      mode: 'login',
      email: '',
      senha: '',
      signup: {
        nome_organizacao: '',
        nome: '',
        email: '',
        senha: '',
        consentimento_lgpd: false,
      },
      mostrarPolitica: false,
      politica: null,
      errorMessage: '',
      loading: false,
    };
  },
  methods: {
    switchMode(next) {
      this.mode = next;
      this.errorMessage = '';
    },
    async togglePolitica() {
      this.mostrarPolitica = !this.mostrarPolitica;
      if (this.mostrarPolitica && !this.politica) {
        try {
          const ctrl = new SystemController();
          this.politica = await ctrl.getPoliticaLgpd();
        } catch (_) {}
      }
    },
    async handleLogin() {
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
    async handleSignup() {
      this.errorMessage = '';
      if (!this.signup.consentimento_lgpd) {
        this.errorMessage = 'Aceite a Política de Privacidade (LGPD) para criar sua conta.';
        return;
      }
      this.loading = true;
      try {
        await auth.signupInstancia({
          ...this.signup,
          origem_instalacao: 'web',
        });
        this.$router.push('/');
      } catch (err) {
        this.errorMessage = err.message || 'Falha ao criar conta';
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
  max-width: 460px;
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
  padding: var(--space-24);
  background-color: var(--bg-card);
}

.login-header {
  margin-bottom: var(--space-16);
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

.logo-text {
  color: var(--text-primary);
}

.login-subtitle {
  font-family: var(--font-sans);
  color: var(--text-secondary);
  font-size: var(--fs-body);
}

.mode-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  width: 100%;
  margin-bottom: var(--space-16);
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-14);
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

.lgpd-check {
  display: flex;
  align-items: flex-start;
  gap: var(--space-8);
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.45;
  cursor: pointer;
}

.lgpd-check input {
  margin-top: 3px;
}

.link-btn {
  background: transparent;
  border: none;
  color: var(--lime-400);
  font-family: var(--font-mono);
  font-size: 11.5px;
  text-align: left;
  cursor: pointer;
  padding: 0;
  text-decoration: underline;
}

.policy-box {
  padding: var(--space-10) var(--space-12);
  border-radius: var(--radius-control);
  background-color: var(--bg-code);
  border: 1px solid var(--border-subtle);
  font-size: 11.5px;
  color: var(--text-secondary);
  display: flex;
  flex-direction: column;
  gap: 4px;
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
