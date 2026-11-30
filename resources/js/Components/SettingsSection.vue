<template>
  <div class="settings-section">
    <div class="section-header">
      <div>
        <h2 class="section-title">Configurações</h2>
        <p class="section-description">Personalize as configurações do sistema.</p>
      </div>
    </div>

    <div class="settings-grid">
      <div class="settings-card card">
        <h3 class="settings-card-title">Geral</h3>
        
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
        <h3 class="settings-card-title">Monitoramento</h3>
        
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
        <h3 class="settings-card-title">Backend</h3>
        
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
        <h3 class="settings-card-title">Gerenciamento de Setores</h3>
        
        <div class="setores-manager">
          <div class="setores-list">
            <div v-for="setor in setores" :key="setor.id_setor" class="setor-item">
              <div class="setor-info">
                <strong>{{ setor.nome }}</strong>
                <span v-if="setor.descricao" class="setor-desc">{{ setor.descricao }}</span>
                <span class="setor-status" :class="setor.ativo ? 'text-success' : 'text-danger'">
                  {{ setor.ativo ? 'Ativo' : 'Inativo' }}
                </span>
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
            <h4 class="form-title">{{ formSetor.id_setor ? 'Editar Setor' : 'Novo Setor' }}</h4>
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
  animation: fadeIn 0.3s ease-in-out;
}

.section-header {
  margin-bottom: 2rem;
}

.section-title {
  font-size: 2rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
}

.section-description {
  color: var(--color-text-secondary);
}

.settings-grid {
  display: grid;
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.settings-card {
  padding: 1.5rem;
}

.settings-card-title {
  font-size: 1.25rem;
  font-weight: 600;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--color-border);
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 0;
  border-bottom: 1px solid var(--color-border);
}

.setting-item:last-child {
  border-bottom: none;
}

.setting-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.setting-label {
  font-weight: 500;
}

.setting-description {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.toggle-switch {
  position: relative;
  display: inline-block;
  width: 50px;
  height: 26px;
  cursor: pointer;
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
  background-color: var(--color-bg-hover);
  transition: 0.3s;
  border-radius: 26px;
}

.toggle-slider:before {
  position: absolute;
  content: "";
  height: 18px;
  width: 18px;
  left: 4px;
  bottom: 4px;
  background-color: white;
  transition: 0.3s;
  border-radius: 50%;
}

input:checked + .toggle-slider {
  background-color: var(--color-primary);
}

input:checked + .toggle-slider:before {
  transform: translateX(24px);
}

.setting-select,
.setting-input {
  padding: 0.5rem 0.75rem;
  background-color: var(--color-bg-hover);
  border: 1px solid var(--color-border);
  border-radius: 0.375rem;
  color: var(--color-text-primary);
  font-size: 0.9375rem;
  min-width: 150px;
}

.setting-select:focus,
.setting-input:focus {
  outline: none;
  border-color: var(--color-primary);
}

.setting-input[type="number"] {
  width: 80px;
}

.setting-input[type="text"] {
  width: 100%;
  max-width: 400px;
}

.settings-actions {
  display: flex;
  gap: 1rem;
}

.setores-manager {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.setores-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-height: 300px;
  overflow-y: auto;
}

.setor-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem;
  background-color: var(--color-bg-hover);
  border-radius: 0.375rem;
}

.setor-info {
  display: flex;
  flex-direction: column;
}

.setor-desc {
  font-size: 0.875rem;
  color: var(--color-text-secondary);
}

.setor-status {
  font-size: 0.75rem;
  font-weight: 600;
}

.text-success { color: var(--color-success); }
.text-danger { color: var(--color-danger); }

.setor-actions {
  display: flex;
  gap: 0.5rem;
}

.setor-form {
  padding-top: 1rem;
  border-top: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.form-actions {
  display: flex;
  gap: 0.5rem;
}
</style>