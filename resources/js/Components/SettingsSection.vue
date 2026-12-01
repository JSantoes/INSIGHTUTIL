<template>
  <div class="settings-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// PARÂMETROS DO SISTEMA</span>
        <h2 class="section-title">Configurações</h2>
        <p class="section-description">Personalize as configurações do sistema.</p>
      </div>
    </div>

    <div class="settings-grid">
      <div class="settings-card card">
        <h3 class="settings-card-title">// GERAL</h3>
        
        <div class="setting-item">
          <div class="setting-info">
            <label class="setting-label">Atualização Automática</label>
            <span class="setting-description">Atualizar dados automaticamente</span>
          </div>
          <label class="toggle-switch">
            <input type="checkbox" v-model="settings.autoUpdate">
            <span class="toggle-slider"></span>
          </label>
        </div>
        
        <div class="setting-item">
          <div class="setting-info">
            <label class="setting-label">Tema Escuro</label>
            <span class="setting-description">Usar tema escuro na interface</span>
          </div>
          <label class="toggle-switch">
            <input type="checkbox" v-model="settings.darkTheme" checked>
            <span class="toggle-slider"></span>
          </label>
        </div>
        
        <div class="setting-item">
          <div class="setting-info">
            <label class="setting-label">Notificações</label>
            <span class="setting-description">Receber notificações de alertas</span>
          </div>
          <label class="toggle-switch">
            <input type="checkbox" v-model="settings.notifications">
            <span class="toggle-slider"></span>
          </label>
        </div>
      </div>

      <div class="settings-card card">
        <h3 class="settings-card-title">// MONITORAMENTO</h3>
        
        <div class="setting-item">
          <div class="setting-info">
            <label class="setting-label">Intervalo de Atualização</label>
            <span class="setting-description">Frequência de atualização dos dados</span>
          </div>
          <select v-model="settings.refreshInterval" class="setting-select">
            <option value="1000">1 segundo</option>
            <option value="3000">3 segundos</option>
            <option value="4000">4 segundos (padrão do agente)</option>
            <option value="5000">5 segundos</option>
            <option value="10000">10 segundos</option>
          </select>
        </div>
        
        <div class="setting-item">
          <div class="setting-info">
            <label class="setting-label">Limite de CPU (%)</label>
            <span class="setting-description">Alerta quando CPU ultrapassar</span>
          </div>
          <input 
            type="number" 
            v-model.number="settings.cpuThreshold" 
            min="0" 
            max="100" 
            class="setting-input"
          >
        </div>
        
        <div class="setting-item">
          <div class="setting-info">
            <label class="setting-label">Limite de Memória (%)</label>
            <span class="setting-description">Alerta quando memória ultrapassar</span>
          </div>
          <input 
            type="number" 
            v-model.number="settings.memoryThreshold" 
            min="0" 
            max="100" 
            class="setting-input"
          >
        </div>
      </div>

      <div class="settings-card card">
        <h3 class="settings-card-title">// BACKEND</h3>
        
        <div class="setting-item">
          <div class="setting-info">
            <label class="setting-label">URL da API</label>
            <span class="setting-description">Endereço do servidor backend (vazio = automático via proxy)</span>
          </div>
          <input 
            type="text" 
            v-model="settings.apiUrl" 
            class="setting-input"
            placeholder="Vazio = automático. Ex.: http://localhost:8000"
          >
        </div>
      </div>

      <!-- Gerenciamento de Setores -->
      <div class="settings-card card">
        <h3 class="settings-card-title">// GERENCIAMENTO DE SETORES</h3>
        
        <div class="setores-manager">
          <div class="setores-list">
            <div v-for="setor in setores" :key="setor.id_setor" class="setor-item">
              <div class="setor-info">
                <div class="setor-title-row">
                  <strong class="setor-name">{{ setor.nome }}</strong>
                  <span :class="['badge', setor.ativo ? 'online' : 'crit']">
                    {{ setor.ativo ? 'Ativo' : 'Inativo' }}
                  </span>
                </div>
                <span v-if="setor.descricao" class="setor-desc">{{ setor.descricao }}</span>
              </div>
              <div class="setor-actions">
                <button class="btn btn-secondary btn-sm" @click="editarSetor(setor)">Editar</button>
                <button class="btn btn-sm" :class="setor.ativo ? 'btn-danger' : 'btn-success'" @click="toggleSetor(setor)">
                  {{ setor.ativo ? 'Desativar' : 'Ativar' }}
                </button>
              </div>
            </div>
          </div>
          
          <div class="setor-form">
            <h4 class="form-title">// {{ formSetor.id_setor ? 'EDITAR SETOR' : 'NOVO SETOR' }}</h4>
            <div class="form-group">
              <label>Nome do Setor</label>
              <input type="text" v-model="formSetor.nome" class="setting-input" placeholder="Ex: Financeiro">
            </div>
            <div class="form-group">
              <label>Descrição</label>
              <input type="text" v-model="formSetor.descricao" class="setting-input" placeholder="Opcional">
            </div>
            <div class="form-actions">
              <button class="btn btn-primary" @click="salvarSetor">Salvar Setor</button>
              <button v-if="formSetor.id_setor" class="btn btn-secondary" @click="cancelarEdicao">Cancelar</button>
            </div>
          </div>
        </div>
      </div>

    </div>

    <div class="settings-actions">
      <button class="btn btn-primary" @click="saveSettings">Salvar Configurações</button>
      <button class="btn btn-secondary" @click="resetSettings">Restaurar Padrão</button>
    </div>
  </div>
</template>

<script>
import SystemController from '../Utils/SystemController';

export default {
  name: 'SettingsSection',
  data() {
    return {
      controller: new SystemController(),
      setores: [],
      formSetor: { id_setor: null, nome: '', descricao: '' },
      settings: {
        autoUpdate: true,
        darkTheme: true,
        notifications: true,
        refreshInterval: 4000,
        cpuThreshold: 80,
        memoryThreshold: 85,
        apiUrl: ''
      }
    }
  },
  mounted() {
    this.loadSettings();
    this.carregarSetores();
  },
  methods: {
    loadSettings() {
      const saved = localStorage.getItem('insightutil_settings');
      if (saved) {
        this.settings = JSON.parse(saved);
      }
    },
    saveSettings() {
      localStorage.setItem('insightutil_settings', JSON.stringify(this.settings));
      alert('Configurações salvas com sucesso!');
    },
    resetSettings() {
      this.settings = {
        autoUpdate: true,
        darkTheme: true,
        notifications: true,
        refreshInterval: 4000,
        cpuThreshold: 80,
        memoryThreshold: 85,
        apiUrl: ''
      };
      this.saveSettings();
    },
    async carregarSetores() {
      this.setores = await this.controller.getSetores();
    },
    editarSetor(setor) {
      this.formSetor = { ...setor };
    },
    cancelarEdicao() {
      this.formSetor = { id_setor: null, nome: '', descricao: '' };
    },
    async toggleSetor(setor) {
      try {
        await this.controller.atualizarSetor(setor.id_setor, { ativo: !setor.ativo });
        this.carregarSetores();
      } catch (err) {
        alert('Erro: ' + err.message);
      }
    },
    async salvarSetor() {
      try {
        if (!this.formSetor.nome) {
          alert('Nome é obrigatório');
          return;
        }
        
        const dados = {
          nome: this.formSetor.nome,
          descricao: this.formSetor.descricao
        };
        
        if (this.formSetor.id_setor) {
          await this.controller.atualizarSetor(this.formSetor.id_setor, dados);
        } else {
          await this.controller.criarSetor(dados);
        }
        
        this.carregarSetores();
        this.cancelarEdicao();
      } catch (err) {
        alert('Erro: ' + err.message);
      }
    }
  }
}
</script>

<style scoped>
.settings-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-24);
}

.section-title {
  margin-bottom: var(--space-4);
}

.settings-grid {
  display: grid;
  gap: var(--space-16);
}

.settings-card {
  padding: var(--space-20);
}

.settings-card-title {
  font-family: var(--font-mono);
  font-size: var(--fs-section-head);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-wide);
  text-transform: uppercase;
  margin-bottom: var(--space-14);
  padding-bottom: var(--space-10);
  border-bottom: 1px solid var(--border-subtle);
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-16);
  padding: var(--space-12) 0;
  border-bottom: 1px solid var(--border-subtle);
}

.setting-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.setting-info {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.setting-label {
  font-family: var(--font-sans);
  font-size: var(--fs-body);
  font-weight: var(--fw-semibold);
  color: var(--text-primary);
}

.setting-description {
  font-family: var(--font-sans);
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.toggle-switch {
  position: relative;
  display: inline-block;
  width: 44px;
  height: 24px;
  cursor: pointer;
  flex-shrink: 0;
}

.toggle-switch input {
  opacity: 0;
  width: 0;
  height: 0;
}

.toggle-slider {
  position: absolute;
  cursor: pointer;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: var(--bg-chip);
  border: 1px solid var(--border-subtle);
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
  border-radius: var(--radius-pill);
}

.toggle-slider:before {
  position: absolute;
  content: "";
  height: var(--space-16);
  width: var(--space-16);
  left: 3px;
  bottom: 3px;
  background-color: var(--text-muted);
  transition: transform var(--transition-fast), background-color var(--transition-fast);
  border-radius: var(--radius-dot);
}

input:checked + .toggle-slider {
  background-color: var(--lime-bg-active);
  border-color: var(--lime-border);
}

input:checked + .toggle-slider:before {
  transform: translateX(20px);
  background-color: var(--lime-400);
}

.setting-select,
.setting-input {
  padding: var(--space-8) var(--space-12);
  background-color: var(--bg-code);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-control);
  color: var(--text-primary);
  font-family: var(--font-mono);
  font-size: var(--fs-code);
  min-width: 150px;
  outline: none;
  transition: border-color var(--transition-fast);
}

.setting-select:focus,
.setting-input:focus {
  border-color: var(--lime-border);
}

.setting-input[type="number"] {
  width: 90px;
}

.setting-input[type="text"] {
  width: 100%;
  max-width: 400px;
}

.settings-actions {
  display: flex;
  gap: var(--space-10);
}

.setores-manager {
  display: flex;
  flex-direction: column;
  gap: var(--space-18);
}

.setores-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-8);
  max-height: 300px;
  overflow-y: auto;
}

.setor-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  padding: var(--space-12) var(--space-14);
  background-color: var(--bg-panel);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-control);
}

.setor-info {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.setor-title-row {
  display: flex;
  align-items: center;
  gap: var(--space-8);
}

.setor-name {
  font-family: var(--font-mono);
  font-size: var(--fs-body);
  color: var(--text-primary);
}

.setor-desc {
  font-family: var(--font-sans);
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.setor-actions {
  display: flex;
  gap: var(--space-8);
}

.setor-form {
  padding-top: var(--space-16);
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: var(--space-12);
}

.form-title {
  font-family: var(--font-mono);
  font-size: var(--fs-section-head);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-wide);
  text-transform: uppercase;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.form-group label {
  font-family: var(--font-mono);
  font-size: var(--fs-kpi-label);
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: var(--ls-wide);
}

.form-actions {
  display: flex;
  gap: var(--space-8);
}
</style>
