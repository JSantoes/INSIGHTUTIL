<template>
  <div class="settings-section">
    <div class="section-header">
      <div>
        <span class="eyebrow">// PARÂMETROS DO SISTEMA</span>
        <h2 class="section-title">Configurações</h2>
        <p class="section-description">
          Personalize o monitoramento, gerencie setores com faixa CIDR Block e bloqueie domínios na rede.
        </p>
      </div>
    </div>

    <!-- Abas de Navegação das Configurações -->
    <div class="settings-tabs">
      <button
        type="button"
        :class="['settings-tab card', { active: activeTab === 'geral' }]"
        @click="activeTab = 'geral'"
      >
        <span class="tab-code">// GERAL</span>
        <strong class="tab-title">Geral &amp; Monitoramento</strong>
        <span class="tab-desc">Tema, atualização automática, alertas e API.</span>
      </button>

      <button
        type="button"
        :class="['settings-tab card', { active: activeTab === 'setores' }]"
        @click="activeTab = 'setores'"
      >
        <span class="tab-code">// REDE &amp; CIDR</span>
        <strong class="tab-title">Setores &amp; CIDR Block ({{ setores.length }})</strong>
        <span class="tab-desc">Faixas de IP, cálculo de capacidade e vínculo de hosts.</span>
      </button>

      <button
        type="button"
        :class="['settings-tab card', { active: activeTab === 'dominios' }]"
        @click="activeTab = 'dominios'"
      >
        <span class="tab-code">// POLÍTICA DNS</span>
        <strong class="tab-title">Bloqueio de Domínios ({{ dominios.length }})</strong>
        <span class="tab-desc">Bloqueio global ou por setor sincronizado com agentes.</span>
      </button>

      <button
        type="button"
        :class="['settings-tab card', { active: activeTab === 'instaladores' }]"
        @click="abrirAbaInstaladores"
      >
        <span class="tab-code">// WINDOWS MSI</span>
        <strong class="tab-title">Instaladores (.MSI)</strong>
        <span class="tab-desc">Baixe o Agente para hosts ou o Setup de nova instância.</span>
      </button>

      <button
        v-if="podeGerenciarUsuarios"
        type="button"
        :class="['settings-tab card', { active: activeTab === 'equipe' }]"
        @click="abrirAbaEquipe"
      >
        <span class="tab-code">// TUTELA &amp; ACESSO</span>
        <strong class="tab-title">Usuários &amp; Equipe ({{ usuarios.length }})</strong>
        <span class="tab-desc">Crie sub-usuários e gerencie a chave de vínculo de agentes.</span>
      </button>

      <button
        type="button"
        :class="['settings-tab card', { active: activeTab === 'lgpd' }]"
        @click="abrirAbaLgpd"
      >
        <span class="tab-code">// COMPLIANCE</span>
        <strong class="tab-title">Privacidade &amp; LGPD</strong>
        <span class="tab-desc">Direitos Art. 18, portabilidade JSON, auditoria e sessões.</span>
      </button>
    </div>

    <!-- ================================================================= -->
    <!-- ABA 1: GERAL, MONITORAMENTO E BACKEND                             -->
    <!-- ================================================================= -->
    <template v-if="activeTab === 'geral'">
      <div v-if="settingsFeedback" :class="['feedback-box', settingsFeedbackType]">
        {{ settingsFeedback }}
      </div>

      <div class="settings-grid">
        <!-- GERAL -->
        <div class="settings-card card">
          <h3 class="settings-card-title">// GERAL</h3>

          <div class="setting-item">
            <div class="setting-info">
              <label class="setting-label">Atualização Automática</label>
              <span class="setting-description">Atualizar monitoramento e topologia automaticamente</span>
            </div>
            <label class="toggle-switch">
              <input type="checkbox" v-model="settings.autoUpdate" @change="applyImmediateSettings('Atualização automática atualizada.')">
              <span class="toggle-slider"></span>
            </label>
          </div>

          <div class="setting-item">
            <div class="setting-info">
              <label class="setting-label">{{ settings.darkTheme ? 'Tema Escuro' : 'Tema Claro' }}</label>
              <span class="setting-description">{{ settings.darkTheme ? 'Tema escuro ativo' : 'Tema claro ativo' }}</span>
            </div>
            <div class="theme-toggle-control">
              <span class="theme-status-label">{{ settings.darkTheme ? 'Escuro' : 'Claro' }}</span>
              <label class="toggle-switch">
                <input
                  type="checkbox"
                  v-model="settings.darkTheme"
                  @change="applyImmediateSettings(settings.darkTheme ? 'Tema Escuro ativado.' : 'Tema Claro ativado.')"
                >
                <span class="toggle-slider"></span>
              </label>
            </div>
          </div>

          <div class="setting-item">
            <div class="setting-info">
              <label class="setting-label">Notificações</label>
              <span class="setting-description">Exibir contador e alertas em tempo real no sino do topo</span>
            </div>
            <label class="toggle-switch">
              <input type="checkbox" v-model="settings.notifications" @change="applyImmediateSettings(settings.notifications ? 'Notificações ativadas.' : 'Notificações pausadas.')">
              <span class="toggle-slider"></span>
            </label>
          </div>
        </div>

        <!-- MONITORAMENTO -->
        <div class="settings-card card">
          <h3 class="settings-card-title">// MONITORAMENTO</h3>

          <div class="setting-item">
            <div class="setting-info">
              <label class="setting-label">Intervalo de Atualização</label>
              <span class="setting-description">Frequência de atualização dos painéis em tempo real</span>
            </div>
            <select
              v-model.number="settings.refreshInterval"
              class="setting-select"
              @change="applyImmediateSettings('Intervalo de atualização aplicado.')"
            >
              <option :value="1000">1 segundo</option>
              <option :value="3000">3 segundos</option>
              <option :value="4000">4 segundos</option>
              <option :value="5000">5 segundos</option>
              <option :value="10000">10 segundos</option>
            </select>
          </div>

          <div class="setting-item">
            <div class="setting-info">
              <label class="setting-label">Limite de CPU (%)</label>
              <span class="setting-description">Disparar alerta e destaque visual quando CPU ultrapassar</span>
            </div>
            <input
              type="number"
              v-model.number="settings.cpuThreshold"
              min="1"
              max="98"
              class="setting-input"
            >
          </div>

          <div class="setting-item">
            <div class="setting-info">
              <label class="setting-label">Limite de Memória (%)</label>
              <span class="setting-description">Disparar alerta e destaque visual quando RAM ultrapassar</span>
            </div>
            <input
              type="number"
              v-model.number="settings.memoryThreshold"
              min="1"
              max="98"
              class="setting-input"
            >
          </div>
        </div>

        <!-- BACKEND -->
        <div class="settings-card card">
          <h3 class="settings-card-title">// BACKEND</h3>

          <div class="setting-item">
            <div class="setting-info">
              <label class="setting-label">URL da API</label>
              <span class="setting-description">Endereço do servidor backend</span>
            </div>
            <div class="api-url-row">
              <input
                type="text"
                v-model="settings.apiUrl"
                class="setting-input"
                placeholder="Automático"
              >
              <button
                type="button"
                class="btn btn-secondary btn-sm"
                :disabled="testingApi"
                @click="testarConexaoApi"
              >
                {{ testingApi ? 'Testando...' : 'Testar Conexão' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <div class="settings-actions">
        <button type="button" class="btn btn-primary" :disabled="savingSettings" @click="saveAllSettings">
          {{ savingSettings ? 'Salvando...' : 'Salvar Configurações' }}
        </button>
        <button type="button" class="btn btn-secondary" :disabled="savingSettings" @click="restoreDefaultSettings">
          Restaurar Padrão
        </button>
      </div>
    </template>

    <!-- ================================================================= -->
    <!-- ABA 2: GERENCIAMENTO DE SETORES & CIDR BLOCK                      -->
    <!-- ================================================================= -->
    <template v-else-if="activeTab === 'setores'">
      <div class="settings-card card">
        <div class="card-top-row">
          <h3 class="settings-card-title no-margin">// GERENCIAMENTO DE SETORES &amp; CIDR BLOCK</h3>
          <button type="button" class="btn btn-secondary btn-sm" @click="carregarSetores">
            Atualizar Lista
          </button>
        </div>

        <p class="section-description blocklist-intro">
          Cadastre setores, defina faixas de rede CIDR ou inclua hosts manualmente.
        </p>

        <div v-if="!podeGerenciar" class="feedback-box error">
          Acesso somente leitura. Apenas administradores e analistas podem gerenciar setores.
        </div>

        <div class="setores-manager">
          <div v-if="setorFeedback" :class="['feedback-box', setorFeedbackType]">
            {{ setorFeedback }}
          </div>

          <!-- Formulário de Setor com Calculadora CIDR Opcional -->
          <div class="setor-form top-form">
            <h4 class="form-title">// {{ formSetor.id_setor ? 'EDITAR SETOR' : 'NOVO SETOR' }}</h4>

            <div class="form-two-cols">
              <div class="form-group">
                <label>Nome do Setor / Sala</label>
                <input
                  type="text"
                  v-model="formSetor.nome"
                  class="setting-input full-input"
                  placeholder="Ex.: Laboratório 01 / Financeiro"
                  :disabled="!podeGerenciar"
                >
              </div>
              <div class="form-group">
                <label>Descrição</label>
                <input
                  type="text"
                  v-model="formSetor.descricao"
                  class="setting-input full-input"
                  placeholder="Ex.: Sala com 40 estações"
                  :disabled="!podeGerenciar"
                >
              </div>
            </div>

            <div class="setting-item cidr-switch-item">
              <div class="setting-info">
                <label class="setting-label">Faixa de IP (CIDR Block)</label>
                <span class="setting-description">
                  Associa automaticamente hosts cujo IP pertença à faixa informada.
                </span>
              </div>
              <label class="toggle-switch">
                <input type="checkbox" v-model="formSetor.usarCidr" :disabled="!podeGerenciar">
                <span class="toggle-slider"></span>
              </label>
            </div>

            <div v-if="formSetor.usarCidr" class="cidr-panel">
              <div class="chip-group">
                <button
                  type="button"
                  :class="['chip', { active: formSetor.modoCidr === 'capacidade' }]"
                  :disabled="!podeGerenciar"
                  @click="formSetor.modoCidr = 'capacidade'"
                >
                  Calcular por IP + Qtd. Dispositivos
                </button>
                <button
                  type="button"
                  :class="['chip', { active: formSetor.modoCidr === 'manual' }]"
                  :disabled="!podeGerenciar"
                  @click="formSetor.modoCidr = 'manual'"
                >
                  Informar CIDR Manual
                </button>
              </div>

              <div v-if="formSetor.modoCidr === 'capacidade'" class="form-two-cols">
                <div class="form-group">
                  <label>IP Base da Rede do Setor</label>
                  <input
                    type="text"
                    v-model="formSetor.ip_base"
                    class="setting-input full-input"
                    placeholder="Ex.: 192.168.10.0"
                    :disabled="!podeGerenciar"
                  />
                </div>
                <div class="form-group">
                  <label>Quantidade de Dispositivos</label>
                  <input
                    type="number"
                    v-model.number="formSetor.quantidade_dispositivos"
                    min="1"
                    max="65534"
                    class="setting-input full-input"
                    placeholder="Ex.: 40"
                    :disabled="!podeGerenciar"
                  />
                </div>
              </div>

              <div v-else class="form-group">
                <label>Bloco CIDR (IPv4/Prefixo)</label>
                <input
                  type="text"
                  v-model="formSetor.cidr_block"
                  class="setting-input full-input"
                  placeholder="Ex.: 192.168.10.0/26"
                  :disabled="!podeGerenciar"
                />
              </div>

              <!-- Preview instantâneo do cálculo CIDR -->
              <div v-if="cidrPreview" class="cidr-preview-box">
                <div class="cidr-preview-title">// CÁLCULO CIDR AUTOMÁTICO</div>
                <div class="cidr-preview-grid">
                  <div>
                    <span class="cp-k">CIDR Block</span>
                    <strong class="cp-v accent">{{ cidrPreview.cidr_block }}</strong>
                  </div>
                  <div>
                    <span class="cp-k">Máscara</span>
                    <strong class="cp-v">{{ cidrPreview.mascara }}</strong>
                  </div>
                  <div>
                    <span class="cp-k">Faixa de Hosts</span>
                    <strong class="cp-v">{{ cidrPreview.primeiro_ip }} – {{ cidrPreview.ultimo_ip }}</strong>
                  </div>
                  <div>
                    <span class="cp-k">Capacidade Útil</span>
                    <strong class="cp-v">{{ cidrPreview.hosts_utilizaveis }} dispositivos</strong>
                  </div>
                </div>
              </div>
              <div v-else-if="cidrPreviewError" class="cidr-error">
                {{ cidrPreviewError }}
              </div>
            </div>

            <!-- Inclusão manual de hosts (ativos e inativos) -->
            <div class="hosts-picker-block">
              <div class="hosts-picker-header">
                <button
                  type="button"
                  class="btn btn-secondary btn-sm"
                  :disabled="!podeGerenciar"
                  @click="toggleHostsPicker"
                >
                  {{ showHostsPicker ? 'Ocultar Hosts' : 'Incluir Hosts' }}
                  ({{ formSetor.host_ids.length }})
                </button>
                <span v-if="formSetor.host_ids.length > 0" class="cidr-range-meta">
                  {{ formSetor.host_ids.length }} host(s) selecionado(s)
                </span>
              </div>

              <div v-if="showHostsPicker" class="hosts-picker-list">
                <div v-if="hostsDisponiveis.length === 0" class="empty-inline">
                  Nenhum host cadastrado no momento.
                </div>
                <label
                  v-for="h in hostsDisponiveis"
                  :key="h.id_host"
                  :class="['host-pick-row', { checked: formSetor.host_ids.includes(h.id_host) }]"
                >
                  <input
                    type="checkbox"
                    :value="h.id_host"
                    v-model="formSetor.host_ids"
                    :disabled="!podeGerenciar"
                  />
                  <div class="host-pick-info">
                    <strong>{{ h.nome }}</strong>
                    <span class="cidr-range-meta">{{ h.ip }}</span>
                    <span v-if="h.id_setor && h.id_setor !== formSetor.id_setor" class="cidr-range-meta">
                      · Atual: {{ nomeSetorPorId(h.id_setor) }}
                    </span>
                  </div>
                  <span :class="['badge', h.status === 'online' ? 'online' : h.status === 'warning' ? 'warning' : 'crit']">
                    {{ h.status === 'online' ? 'Ativo' : h.status === 'warning' ? 'Inativo' : 'Offline' }}
                  </span>
                </label>
              </div>
            </div>

            <div class="form-actions">
              <button
                type="button"
                class="btn btn-primary"
                :disabled="!podeGerenciar || savingSetor"
                @click="salvarSetor"
              >
                {{ savingSetor ? 'Salvando...' : (formSetor.id_setor ? 'Atualizar Setor' : 'Salvar Setor') }}
              </button>
              <button
                v-if="formSetor.id_setor"
                type="button"
                class="btn btn-secondary"
                @click="cancelarEdicao"
              >
                Cancelar Edição
              </button>
            </div>
          </div>

          <!-- Lista de Setores Cadastrados -->
          <div class="setores-list-wrapper">
            <h4 class="form-title">// SETORES CADASTRADOS ({{ setores.length }})</h4>

            <div v-if="setores.length === 0" class="empty-inline">
              Nenhum setor cadastrado ainda. Utilize o formulário acima para criar o primeiro setor.
            </div>

            <div v-else class="setores-list">
              <div v-for="setor in setores" :key="setor.id_setor" class="setor-item">
                <div class="setor-info">
                  <div class="setor-title-row">
                    <strong class="setor-name">{{ setor.nome }}</strong>
                    <span :class="['badge', setor.ativo ? 'online' : 'crit']">
                      {{ setor.ativo ? 'Ativo' : 'Inativo' }}
                    </span>
                    <span v-if="setor.cidr_block" class="badge info">
                      {{ setor.cidr_block }}
                    </span>
                    <span class="hosts-count-pill">
                      {{ setor.total_hosts || 0 }}<span v-if="setor.capacidade_hosts">/{{ setor.capacidade_hosts }}</span> hosts
                    </span>
                  </div>
                  <span v-if="setor.descricao" class="setor-desc">{{ setor.descricao }}</span>
                  <span v-if="setor.cidr_info" class="cidr-range-meta">
                    Faixa útil: {{ setor.cidr_info.primeiro_ip }} – {{ setor.cidr_info.ultimo_ip }}
                    · Máscara: {{ setor.cidr_info.mascara }}
                    · Capacidade da sub-rede: {{ setor.cidr_info.hosts_utilizaveis }} hosts
                  </span>
                </div>
                <div class="setor-actions">
                  <button
                    v-if="setor.cidr_block && setor.ativo"
                    type="button"
                    class="btn btn-primary btn-sm"
                    :disabled="!podeGerenciar"
                    title="Vincular automaticamente hosts cujo IP pertence a esta faixa CIDR"
                    @click="sincronizarHosts(setor)"
                  >
                    Sincronizar IPs
                  </button>
                  <button
                    type="button"
                    class="btn btn-secondary btn-sm"
                    :disabled="!podeGerenciar"
                    @click="editarSetorComHosts(setor)"
                  >
                    Incluir Hosts
                  </button>
                  <button
                    type="button"
                    class="btn btn-secondary btn-sm"
                    :disabled="!podeGerenciar"
                    @click="editarSetor(setor)"
                  >
                    Editar
                  </button>
                  <button
                    type="button"
                    class="btn btn-sm"
                    :class="setor.ativo ? 'btn-danger' : 'btn-success'"
                    :disabled="!podeGerenciar"
                    @click="toggleSetor(setor)"
                  >
                    {{ setor.ativo ? 'Desativar' : 'Ativar' }}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ================================================================= -->
    <!-- ABA 3: BLOQUEIO DE DOMÍNIOS                                       -->
    <!-- ================================================================= -->
    <template v-else-if="activeTab === 'dominios'">
      <div class="settings-card card">
        <div class="card-top-row">
          <h3 class="settings-card-title no-margin">// BLOQUEIO DE DOMÍNIOS</h3>
          <button type="button" class="btn btn-secondary btn-sm" @click="carregarDominios">
            Atualizar Lista
          </button>
        </div>

        <p class="section-description blocklist-intro">
          Cadastre domínios que devem ser bloqueados nos hosts monitorados (globalmente ou por setor específico).
          Os agentes sincronizam automaticamente esta lista de bloqueio a cada 30 segundos.
        </p>

        <div v-if="!podeGerenciar" class="feedback-box error">
          Seu perfil ({{ userPapel || 'operador' }}) possui acesso somente leitura para bloqueio de domínios.
        </div>

        <div v-if="dominioFeedback" :class="['feedback-box', dominioFeedbackType]">
          {{ dominioFeedback }}
        </div>

        <div class="domain-form">
          <div class="form-three-cols">
            <div class="form-group">
              <label>Domínio a bloquear</label>
              <input
                type="text"
                v-model="formDominio.dominio"
                class="setting-input full-input"
                placeholder="Ex.: facebook.com ou tiktok.com"
                :disabled="!podeGerenciar"
                @keyup.enter="adicionarDominio"
              />
            </div>
            <div class="form-group">
              <label>Escopo (Global ou Setor)</label>
              <select v-model="formDominio.id_setor" class="setting-select full-input" :disabled="!podeGerenciar">
                <option value="">Global</option>
                <option v-for="s in setores" :key="s.id_setor" :value="s.id_setor">
                  {{ s.nome }}
                </option>
              </select>
            </div>
            <div class="form-group">
              <label>Motivo</label>
              <input
                type="text"
                v-model="formDominio.motivo"
                class="setting-input full-input"
                placeholder="Ex.: Política de acesso"
                :disabled="!podeGerenciar"
                @keyup.enter="adicionarDominio"
              />
            </div>
          </div>

          <div class="form-actions">
            <button
              type="button"
              class="btn btn-primary"
              :disabled="!podeGerenciar || savingDominio"
              @click="adicionarDominio"
            >
              {{ savingDominio ? 'Bloqueando...' : 'Bloquear Domínio' }}
            </button>
          </div>
        </div>

        <div v-if="dominios.length === 0" class="empty-inline domains-list">
          Nenhum domínio bloqueado cadastrado.
        </div>

        <div v-else class="setores-list domains-list">
          <div v-for="dom in dominios" :key="dom.id_dominio" class="setor-item">
            <div class="setor-info">
              <div class="setor-title-row">
                <strong class="setor-name">{{ dom.dominio }}</strong>
                <span :class="['badge', dom.ativo ? 'crit' : 'info']">
                  {{ dom.ativo ? 'Bloqueado' : 'Inativo' }}
                </span>
                <span class="hosts-count-pill">
                  {{ dom.setor_nome ? `Setor: ${dom.setor_nome}` : 'Global' }}
                </span>
              </div>
              <span v-if="dom.motivo" class="setor-desc">{{ dom.motivo }}</span>
            </div>

            <div class="setor-actions">
              <button
                type="button"
                class="btn btn-sm"
                :class="dom.ativo ? 'btn-secondary' : 'btn-success'"
                :disabled="!podeGerenciar"
                @click="toggleDominio(dom)"
              >
                {{ dom.ativo ? 'Desativar' : 'Reativar' }}
              </button>
              <button
                type="button"
                class="btn btn-danger btn-sm"
                :disabled="!podeGerenciar"
                @click="removerDominio(dom)"
              >
                Remover
              </button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ================================================================= -->
    <!-- ABA 4: DOWNLOAD DE INSTALADORES WINDOWS (.MSI)                    -->
    <!-- ================================================================= -->
    <template v-else-if="activeTab === 'instaladores'">
      <div class="settings-card card">
        <div class="card-top-row">
          <h3 class="settings-card-title no-margin">// INSTALADORES WINDOWS (.MSI)</h3>
          <button type="button" class="btn btn-secondary btn-sm" @click="carregarInstaladores">
            Atualizar Status
          </button>
        </div>

        <p class="section-description blocklist-intro">
          Baixe o instalador do Agente para conectar novos computadores à sua instância em tempo real,
          ou o instalador completo do InsightUtil para implantar uma nova instância em outro dispositivo.
        </p>

        <div v-if="downloadFeedback" :class="['feedback-box', downloadFeedbackType]" style="margin-bottom: 14px;">
          {{ downloadFeedback }}
        </div>

        <!-- Dados de conexão desta instância -->
        <div v-if="instaladoresInfo" class="cidr-preview-box" style="margin-bottom: 16px;">
          <div class="cidr-preview-title">// DADOS PARA CONECTAR AGENTES NESTA INSTÂNCIA</div>
          <div class="cidr-preview-grid">
            <div>
              <span class="cp-k">URL da Instância</span>
              <strong class="cp-v accent">{{ instaladoresInfo.instancia_url }}</strong>
              <div style="margin-top: 6px;">
                <button type="button" class="btn btn-secondary btn-sm" @click="copiarTexto(instaladoresInfo.instancia_url, 'URL da instância')">
                  Copiar URL
                </button>
              </div>
            </div>
            <div>
              <span class="cp-k">Chave de Vínculo de Agentes</span>
              <strong v-if="ultimaChaveOrg" class="cp-v accent">{{ ultimaChaveOrg }}</strong>
              <strong v-else class="cp-v">
                {{
                  instaladoresInfo.enrollment_key_configurada
                    ? 'Chave configurada — clique abaixo para gerar e copiar uma nova chave completa'
                    : 'Clique abaixo para gerar sua chave de acesso'
                }}
              </strong>
              <div class="form-actions" style="margin-top: 6px;">
                <button
                  v-if="ultimaChaveOrg"
                  type="button"
                  class="btn btn-primary btn-sm"
                  @click="copiarTexto(ultimaChaveOrg, 'Chave de Vínculo da Organização')"
                >
                  Copiar Chave
                </button>
                <button
                  v-if="instaladoresInfo.pode_gerar_chave_org"
                  type="button"
                  :class="['btn', 'btn-sm', ultimaChaveOrg ? 'btn-secondary' : 'btn-primary']"
                  :disabled="rotacionandoChave"
                  @click="rotacionarChaveOrg"
                >
                  {{ rotacionandoChave ? 'Gerando...' : (ultimaChaveOrg ? 'Gerar Nova Chave' : 'Gerar Chave de Acesso') }}
                </button>
                <button
                  v-if="instaladoresInfo.bootstrap_key"
                  type="button"
                  class="btn btn-secondary btn-sm"
                  @click="copiarTexto(instaladoresInfo.bootstrap_key, 'Chave Global Bootstrap')"
                >
                  Copiar Chave Global
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Cards de Download dos 2 MSIs -->
        <div class="form-two-cols">
          <div class="setor-item msi-card">
            <div class="setor-info">
              <div class="setor-title-row">
                <strong class="setor-name">InsightUtil-Agente.msi</strong>
                <span :class="['badge', instaladoresInfo?.instaladores?.agente?.disponivel ? 'online' : 'warning']">
                  {{ instaladoresInfo?.instaladores?.agente?.disponivel ? 'Disponível' : 'Não gerado' }}
                </span>
              </div>
              <span class="setor-desc">
                Instale nos dispositivos Windows que deseja monitorar. Inclui configurador gráfico,
                auto-inicialização com o Windows, telemetria em tempo real via WebSocket e bloqueio de domínios.
              </span>
              <span v-if="instaladoresInfo?.instaladores?.agente?.disponivel" class="cidr-range-meta">
                Versão {{ instaladoresInfo.instaladores.agente.versao }} · {{ instaladoresInfo.instaladores.agente.tamanho_mb }} MB
                <br v-if="instaladoresInfo.instaladores.agente.sha256" />
                <span v-if="instaladoresInfo.instaladores.agente.sha256">SHA-256: {{ instaladoresInfo.instaladores.agente.sha256.slice(0, 24) }}…</span>
              </span>
            </div>
            <div class="form-actions" style="margin-top: 10px;">
              <button
                type="button"
                class="btn btn-primary"
                :disabled="!instaladoresInfo?.instaladores?.agente?.disponivel || downloadingMsi === 'agente'"
                @click="baixarMsi('agente')"
              >
                {{ downloadingMsi === 'agente' ? 'Baixando...' : 'Baixar InsightUtil-Agente.msi' }}
              </button>
            </div>
          </div>

          <div class="setor-item msi-card">
            <div class="setor-info">
              <div class="setor-title-row">
                <strong class="setor-name">InsightUtil-Setup.msi</strong>
                <span :class="['badge', instaladoresInfo?.instaladores?.setup?.disponivel ? 'online' : 'warning']">
                  {{ instaladoresInfo?.instaladores?.setup?.disponivel ? 'Disponível' : 'Não gerado' }}
                </span>
              </div>
              <span class="setor-desc">
                Instalação completa de uma nova instância InsightUtil (Servidor FastAPI + Painel Web +
                Assistente de configuração PostgreSQL, migrations e super-admin + Agente local opcional).
              </span>
              <span v-if="instaladoresInfo?.instaladores?.setup?.disponivel" class="cidr-range-meta">
                Versão {{ instaladoresInfo.instaladores.setup.versao }} · {{ instaladoresInfo.instaladores.setup.tamanho_mb }} MB
                <br v-if="instaladoresInfo.instaladores.setup.sha256" />
                <span v-if="instaladoresInfo.instaladores.setup.sha256">SHA-256: {{ instaladoresInfo.instaladores.setup.sha256.slice(0, 24) }}…</span>
              </span>
            </div>
            <div class="form-actions" style="margin-top: 10px;">
              <button
                type="button"
                class="btn btn-primary"
                :disabled="!instaladoresInfo?.instaladores?.setup?.disponivel || downloadingMsi === 'setup'"
                @click="baixarMsi('setup')"
              >
                {{ downloadingMsi === 'setup' ? 'Baixando...' : 'Baixar InsightUtil-Setup.msi' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ================================================================= -->
    <!-- ABA 5: USUÁRIOS & EQUIPE (TUTELA DA ORGANIZAÇÃO)                  -->
    <!-- ================================================================= -->
    <template v-else-if="activeTab === 'equipe' && podeGerenciarUsuarios">
      <div class="settings-card card">
        <div class="card-top-row">
          <h3 class="settings-card-title no-margin">// USUÁRIOS &amp; TUTELA DA ORGANIZAÇÃO</h3>
          <button type="button" class="btn btn-secondary btn-sm" @click="carregarEquipe">
            Atualizar Lista
          </button>
        </div>

        <p class="section-description blocklist-intro">
          Crie e gerencie contas vinculadas à sua organização.
        </p>

        <div v-if="equipeFeedback" :class="['feedback-box', equipeFeedbackType]" style="margin-bottom: 12px;">
          {{ equipeFeedback }}
        </div>

        <div v-if="minhaOrg" class="cidr-preview-box" style="margin-bottom: 16px;">
          <div class="cidr-preview-title">// ORGANIZAÇÃO SOB SUA TUTELA</div>
          <div class="cidr-preview-grid">
            <div>
              <span class="cp-k">Nome</span>
              <strong class="cp-v accent">{{ minhaOrg.nome }}</strong>
            </div>
            <div>
              <span class="cp-k">Hosts Vinculados</span>
              <strong class="cp-v">{{ minhaOrg.total_hosts }}</strong>
            </div>
            <div>
              <span class="cp-k">Usuários</span>
              <strong class="cp-v">{{ minhaOrg.total_usuarios }}</strong>
            </div>
            <div>
              <span class="cp-k">Chave de Agentes</span>
              <strong class="cp-v">{{ minhaOrg.enrollment_key_prefix || 'Não gerada' }}</strong>
            </div>
          </div>
        </div>

        <div class="setor-form top-form" style="margin-bottom: 16px;">
          <h4 class="form-title">// CRIAR SUB-USUÁRIO NA ORGANIZAÇÃO</h4>
          <div class="form-two-cols">
            <div class="form-group">
              <label>Nome</label>
              <input v-model="formUsuario.nome" type="text" class="setting-input full-input" placeholder="Ex.: Ana Silva" />
            </div>
            <div class="form-group">
              <label>E-mail</label>
              <input v-model="formUsuario.email" type="email" class="setting-input full-input" placeholder="ana@empresa.com" />
            </div>
            <div class="form-group">
              <label>Senha inicial</label>
              <input v-model="formUsuario.senha" type="password" class="setting-input full-input" placeholder="Mín. 8 caracteres, letras e números" />
            </div>
            <div class="form-group">
              <label>Papel de Acesso</label>
              <select v-model="formUsuario.papel" class="setting-select full-input">
                <option value="operador">Operador</option>
                <option value="analista">Analista</option>
                <option value="admin">Administrador</option>
              </select>
            </div>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-primary" :disabled="savingUsuario" @click="criarUsuarioEquipe">
              {{ savingUsuario ? 'Criando...' : 'Criar Usuário' }}
            </button>
          </div>
        </div>

        <div v-if="usuarios.length === 0" class="empty-inline">
          Nenhum usuário encontrado nesta organização.
        </div>
        <div v-else class="setores-list">
          <div v-for="u in usuarios" :key="u.id_user" class="setor-item">
            <div class="setor-info">
              <div class="setor-title-row">
                <strong class="setor-name">{{ u.nome }}</strong>
                <span :class="['badge', u.papel === 'oraculo' ? 'warning' : u.papel === 'admin' ? 'online' : 'info']">
                  {{ u.papel }}
                </span>
                <span :class="['badge', u.ativo ? 'online' : 'crit']">
                  {{ u.ativo ? 'Ativo' : 'Inativo' }}
                </span>
              </div>
              <span class="setor-desc">{{ u.email }}</span>
            </div>
            <div v-if="u.papel !== 'oraculo'" class="setor-actions">
              <select
                class="setting-select"
                :value="u.papel"
                @change="alterarPapelUsuario(u, $event.target.value)"
              >
                <option value="operador">operador</option>
                <option value="analista">analista</option>
                <option value="admin">admin</option>
              </select>
              <button
                type="button"
                class="btn btn-sm"
                :class="u.ativo ? 'btn-danger' : 'btn-success'"
                @click="toggleAtivoUsuario(u)"
              >
                {{ u.ativo ? 'Desativar' : 'Ativar' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ================================================================= -->
    <!-- ABA 6: PRIVACIDADE, LGPD & AUDITORIA                              -->
    <!-- ================================================================= -->
    <template v-else-if="activeTab === 'lgpd'">
      <div class="settings-card card">
        <div class="card-top-row">
          <h3 class="settings-card-title no-margin">// PRIVACIDADE, CONFORMIDADE LGPD &amp; SEGURANÇA</h3>
          <button type="button" class="btn btn-secondary btn-sm" @click="carregarDadosLgpd">
            Atualizar
          </button>
        </div>

        <div v-if="lgpdFeedback" :class="['feedback-box', lgpdFeedbackType]" style="margin-bottom: 14px;">
          {{ lgpdFeedback }}
        </div>

        <div v-if="politicaLgpd" class="cidr-preview-box" style="margin-bottom: 16px;">
          <div class="cidr-preview-title">// POLÍTICA DE PRIVACIDADE — LEI Nº 13.709/2018 (v{{ politicaLgpd.versao_termos }})</div>
          <p class="setor-desc"><strong>Encarregado (DPO):</strong> {{ politicaLgpd.encarregado_dpo }}</p>
          <p class="setor-desc">
            <strong>Escopo estrito de telemetria:</strong>
            {{ politicaLgpd.dados_coletados.dados_nao_coletados[0] }}
          </p>
          <p class="setor-desc">
            <strong>Retenção:</strong>
            Telemetria: {{ politicaLgpd.retencao.metricas_telemetria_dias }} dias ·
            Logs de auditoria: {{ politicaLgpd.retencao.logs_auditoria_dias }} dias.
          </p>
        </div>

        <div class="form-actions" style="margin-bottom: 18px;">
          <button type="button" class="btn btn-primary" @click="baixarMeusDadosLgpd">
            Exportar Meus Dados (JSON)
          </button>
          <button type="button" class="btn btn-secondary" @click="encerrarTodasSessoes">
            Encerrar Todas as Sessões Ativas
          </button>
          <button
            v-if="userPapel !== 'oraculo'"
            type="button"
            class="btn btn-danger"
            @click="solicitarAnonimizacaoConta"
          >
            Excluir Minha Conta
          </button>
        </div>

        <div class="audit-header-row" style="margin-bottom: 10px;">
          <h4 class="form-title" style="margin: 0;">// LOGS DE AUDITORIA DE SEGURANÇA ({{ auditTotal }})</h4>
          <span v-if="auditTotal > 0" class="cidr-range-meta">
            Exibindo {{ auditRangeStart }}–{{ auditRangeEnd }} de {{ auditTotal }} · Página {{ auditPage }} de {{ auditTotalPages }}
          </span>
        </div>
        <div v-if="auditoriaLogs.length === 0" class="empty-inline">
          Nenhum registro de auditoria disponível.
        </div>
        <template v-else>
          <div class="setores-list">
            <div v-for="log in auditoriaLogs" :key="log.id_log" class="setor-item">
              <div class="setor-info">
                <div class="setor-title-row">
                  <span class="badge info">{{ log.acao }}</span>
                  <span class="setor-desc">{{ log.usuario_email || 'Sistema' }}</span>
                  <span class="cidr-range-meta">{{ log.ip_origem || '' }}</span>
                </div>
                <span class="setor-desc">{{ log.detalhes || '—' }}</span>
              </div>
              <span class="cidr-range-meta">{{ formatDateBr(log.criado_em) }}</span>
            </div>
          </div>

          <div v-if="auditTotalPages > 1" class="pagination-bar">
            <button
              type="button"
              class="btn btn-secondary btn-sm"
              :disabled="auditPage <= 1 || loadingAuditLgpd"
              @click="irParaPaginaAuditoriaLgpd(auditPage - 1)"
            >
              &laquo; Anterior
            </button>

            <div class="pagination-pages">
              <button
                v-for="p in auditVisiblePages"
                :key="p"
                type="button"
                :class="['btn', 'btn-sm', p === auditPage ? 'btn-primary' : 'btn-secondary']"
                :disabled="loadingAuditLgpd"
                @click="irParaPaginaAuditoriaLgpd(p)"
              >
                {{ p }}
              </button>
            </div>

            <button
              type="button"
              class="btn btn-secondary btn-sm"
              :disabled="auditPage >= auditTotalPages || loadingAuditLgpd"
              @click="irParaPaginaAuditoriaLgpd(auditPage + 1)"
            >
              Próxima &raquo;
            </button>
          </div>
        </template>
      </div>
    </template>
  </div>
</template>

<script>
import auth from '../Utils/auth';
import SystemController from '../Utils/SystemController';
import { getSettings, saveSettings, resetSettings } from '../Utils/settingsStore';

function ipv4ToInt(ip) {
  const parts = (ip || '').trim().split('.');
  if (parts.length !== 4) return null;
  let num = 0;
  for (const p of parts) {
    if (!/^\d+$/.test(p)) return null;
    const oct = Number(p);
    if (oct < 0 || oct > 255) return null;
    num = (num * 256) + oct;
  }
  return num >>> 0;
}

function intToIpv4(num) {
  const u = num >>> 0;
  return [
    (u >>> 24) & 255,
    (u >>> 16) & 255,
    (u >>> 8) & 255,
    u & 255
  ].join('.');
}

function calcularCidrLocal(ipStr, prefix) {
  const ipInt = ipv4ToInt(ipStr);
  if (ipInt === null || prefix < 8 || prefix > 32) return null;
  const mask = prefix === 0 ? 0 : (~0 << (32 - prefix)) >>> 0;
  const net = (ipInt & mask) >>> 0;
  const total = Math.pow(2, 32 - prefix);
  const broadcast = (net + total - 1) >>> 0;
  const primeiro = prefix <= 30 ? (net + 1) >>> 0 : net;
  const ultimo = prefix <= 30 ? (broadcast - 1) >>> 0 : broadcast;
  const utilizaveis = prefix <= 30 ? Math.max(total - 2, 0) : total;
  return {
    cidr_block: `${intToIpv4(net)}/${prefix}`,
    rede: intToIpv4(net),
    mascara: intToIpv4(mask),
    prefixo: prefix,
    primeiro_ip: intToIpv4(primeiro),
    ultimo_ip: intToIpv4(ultimo),
    broadcast: intToIpv4(broadcast),
    hosts_utilizaveis: utilizaveis
  };
}

export default {
  name: 'SettingsSection',
  data() {
    return {
      controller: new SystemController(),
      activeTab: 'geral',
      userPapel: auth.getUserPapel() || '',
      settings: getSettings(),
      settingsFeedback: '',
      settingsFeedbackType: 'success',
      savingSettings: false,
      testingApi: false,
      setores: [],
      hostsDisponiveis: [],
      showHostsPicker: false,
      setorFeedback: '',
      setorFeedbackType: 'success',
      savingSetor: false,
      formSetor: {
        id_setor: null,
        nome: '',
        descricao: '',
        usarCidr: false,
        modoCidr: 'capacidade',
        ip_base: '',
        quantidade_dispositivos: 40,
        cidr_block: '',
        host_ids: []
      },
      dominios: [],
      dominioFeedback: '',
      dominioFeedbackType: 'success',
      savingDominio: false,
      formDominio: {
        dominio: '',
        id_setor: '',
        motivo: ''
      },
      instaladoresInfo: null,
      downloadingMsi: '',
      downloadFeedback: '',
      downloadFeedbackType: 'success',
      ultimaChaveOrg: '',
      rotacionandoChave: false,
      minhaOrg: null,
      usuarios: [],
      equipeFeedback: '',
      equipeFeedbackType: 'success',
      savingUsuario: false,
      formUsuario: {
        nome: '',
        email: '',
        senha: '',
        papel: 'operador'
      },
      politicaLgpd: null,
      auditoriaLogs: [],
      auditPage: 1,
      auditPageSize: 20,
      auditTotal: 0,
      auditTotalPages: 1,
      loadingAuditLgpd: false,
      lgpdFeedback: '',
      lgpdFeedbackType: 'success'
    };
  },
  computed: {
    podeGerenciar() {
      const papel = (this.userPapel || '').toLowerCase();
      return papel === 'oraculo' || papel === 'admin' || papel === 'analista';
    },
    podeGerenciarUsuarios() {
      const papel = (this.userPapel || '').toLowerCase();
      return papel === 'oraculo' || papel === 'admin';
    },
    cidrPreviewResult() {
      if (!this.formSetor.usarCidr) return { info: null, error: '' };
      if (this.formSetor.modoCidr === 'capacidade') {
        const ip = (this.formSetor.ip_base || '').trim().split('/')[0];
        const qtd = Number(this.formSetor.quantidade_dispositivos);
        if (!ip) return { info: null, error: '' };
        if (ipv4ToInt(ip) === null) return { info: null, error: 'IP base inválido. Ex.: 192.168.10.0' };
        if (!qtd || qtd < 1 || qtd > 65534) {
          return { info: null, error: 'Informe entre 1 e 65534 dispositivos.' };
        }
        const bits = Math.max(2, Math.ceil(Math.log2(qtd + 2)));
        const prefix = 32 - bits;
        return { info: calcularCidrLocal(ip, prefix), error: '' };
      }

      const raw = (this.formSetor.cidr_block || '').trim();
      if (!raw) return { info: null, error: '' };
      const [ip, prefStr] = raw.split('/');
      const pref = Number(prefStr);
      if (!prefStr || Number.isNaN(pref) || pref < 8 || pref > 32 || ipv4ToInt(ip) === null) {
        return { info: null, error: 'Formato CIDR inválido. Use IPv4/prefixo (ex.: 192.168.10.0/26).' };
      }
      return { info: calcularCidrLocal(ip, pref), error: '' };
    },
    cidrPreview() {
      return this.cidrPreviewResult.info;
    },
    cidrPreviewError() {
      return this.cidrPreviewResult.error;
    },
    auditRangeStart() {
      if (this.auditTotal === 0) return 0;
      return (this.auditPage - 1) * this.auditPageSize + 1;
    },
    auditRangeEnd() {
      return Math.min(this.auditPage * this.auditPageSize, this.auditTotal);
    },
    auditVisiblePages() {
      const total = this.auditTotalPages;
      const cur = this.auditPage;
      const start = Math.max(1, cur - 2);
      const end = Math.min(total, start + 4);
      const adjStart = Math.max(1, end - 4);
      const pages = [];
      for (let i = adjStart; i <= end; i += 1) pages.push(i);
      return pages;
    }
  },
  mounted() {
    this.settings = getSettings();
    try {
      const savedKey = sessionStorage.getItem('insightutil_new_enrollment_key');
      if (savedKey) {
        this.ultimaChaveOrg = savedKey;
      }
    } catch (_) {}
    this.carregarLimiaresBackend();
    this.carregarSetores();
    this.carregarHostsDisponiveis();
    this.carregarDominios();
    this.carregarInstaladores();
    if (this.podeGerenciarUsuarios) {
      this.carregarEquipe();
    }
  },
  methods: {
    showSettingsFeedback(message, type = 'success') {
      this.settingsFeedback = message;
      this.settingsFeedbackType = type;
    },
    applyImmediateSettings(message = '') {
      this.settings = saveSettings(this.settings);
      if (message) {
        this.showSettingsFeedback(message, 'success');
      }
    },
    async carregarLimiaresBackend() {
      try {
        const limiares = await this.controller.getAlertasLimiares();
        if (limiares && typeof limiares.cpu_threshold === 'number') {
          this.settings.cpuThreshold = limiares.cpu_threshold;
          this.settings.memoryThreshold = limiares.memory_threshold;
        }
      } catch (_) {
        // mantém limiares locais caso o endpoint não responda
      }
    },
    async saveAllSettings() {
      this.savingSettings = true;
      this.settingsFeedback = '';
      try {
        this.settings = saveSettings(this.settings);
        if (this.podeGerenciar) {
          await this.controller.atualizarAlertasLimiares({
            cpu_threshold: Number(this.settings.cpuThreshold),
            memory_threshold: Number(this.settings.memoryThreshold)
          });
        }
        this.showSettingsFeedback('Configurações salvas com sucesso.', 'success');
      } catch (err) {
        this.showSettingsFeedback(
          `Preferências locais salvas, mas falha ao sincronizar limiares no backend: ${err.message}`,
          'error'
        );
      } finally {
        this.savingSettings = false;
      }
    },
    async restoreDefaultSettings() {
      this.savingSettings = true;
      try {
        this.settings = resetSettings();
        if (this.podeGerenciar) {
          await this.controller.atualizarAlertasLimiares({
            cpu_threshold: this.settings.cpuThreshold,
            memory_threshold: this.settings.memoryThreshold
          });
        }
        this.showSettingsFeedback('Configurações restauradas para o padrão de fábrica.', 'success');
      } catch (err) {
        this.showSettingsFeedback(`Padrões locais restaurados (${err.message}).`, 'error');
      } finally {
        this.savingSettings = false;
      }
    },
    async testarConexaoApi() {
      this.testingApi = true;
      this.settingsFeedback = '';
      try {
        await this.controller.testarConexaoBackend(this.settings.apiUrl);
        this.showSettingsFeedback('Conexão com a API bem-sucedida.', 'success');
      } catch (err) {
        this.showSettingsFeedback(`Não foi possível conectar na API: ${err.message}`, 'error');
      } finally {
        this.testingApi = false;
      }
    },
    // ====== Setores & CIDR Block ======
    async carregarSetores() {
      this.setores = await this.controller.getSetores();
    },
    async carregarHostsDisponiveis() {
      try {
        const data = await this.controller.getAllSystemData();
        this.hostsDisponiveis = Array.isArray(data?.hosts) ? data.hosts : [];
      } catch (_) {
        this.hostsDisponiveis = [];
      }
    },
    nomeSetorPorId(idSetor) {
      const s = this.setores.find(item => item.id_setor === idSetor);
      return s ? s.nome : `#${idSetor}`;
    },
    async toggleHostsPicker() {
      this.showHostsPicker = !this.showHostsPicker;
      if (this.showHostsPicker) {
        await this.carregarHostsDisponiveis();
      }
    },
    editarSetor(setor) {
      this.setorFeedback = '';
      this.formSetor = {
        id_setor: setor.id_setor,
        nome: setor.nome,
        descricao: setor.descricao || '',
        usarCidr: Boolean(setor.cidr_block),
        modoCidr: setor.cidr_block ? 'manual' : 'capacidade',
        ip_base: setor.cidr_info?.rede || '',
        quantidade_dispositivos: setor.capacidade_hosts || 40,
        cidr_block: setor.cidr_block || '',
        host_ids: Array.isArray(setor.host_ids) ? [...setor.host_ids] : []
      };
    },
    async editarSetorComHosts(setor) {
      this.editarSetor(setor);
      this.showHostsPicker = true;
      await this.carregarHostsDisponiveis();
    },
    cancelarEdicao() {
      this.showHostsPicker = false;
      this.formSetor = {
        id_setor: null,
        nome: '',
        descricao: '',
        usarCidr: false,
        modoCidr: 'capacidade',
        ip_base: '',
        quantidade_dispositivos: 40,
        cidr_block: '',
        host_ids: []
      };
    },
    async toggleSetor(setor) {
      this.setorFeedback = '';
      try {
        await this.controller.atualizarSetor(setor.id_setor, { ativo: !setor.ativo });
        this.setorFeedback = `Setor "${setor.nome}" ${setor.ativo ? 'desativado' : 'ativado'} com sucesso.`;
        this.setorFeedbackType = 'success';
        await this.carregarSetores();
      } catch (err) {
        this.setorFeedback = `Erro: ${err.message}`;
        this.setorFeedbackType = 'error';
      }
    },
    async sincronizarHosts(setor) {
      this.setorFeedback = '';
      try {
        const res = await this.controller.sincronizarHostsSetor(setor.id_setor);
        this.setorFeedback = `Setor "${res.nome}" sincronizado: ${res.hosts_sincronizados || 0} host(s) enquadrado(s) na faixa ${res.cidr_block}.`;
        this.setorFeedbackType = 'success';
        await this.carregarSetores();
      } catch (err) {
        this.setorFeedback = `Erro ao sincronizar: ${err.message}`;
        this.setorFeedbackType = 'error';
      }
    },
    async salvarSetor() {
      this.setorFeedback = '';
      if (!this.formSetor.nome.trim()) {
        this.setorFeedback = 'O nome do setor é obrigatório.';
        this.setorFeedbackType = 'error';
        return;
      }

      const dados = {
        nome: this.formSetor.nome.trim(),
        descricao: (this.formSetor.descricao || '').trim() || null
      };

      if (this.showHostsPicker || this.formSetor.host_ids.length > 0 || this.formSetor.id_setor) {
        dados.host_ids = [...this.formSetor.host_ids];
      }

      if (this.formSetor.usarCidr) {
        if (this.cidrPreviewError) {
          this.setorFeedback = this.cidrPreviewError;
          this.setorFeedbackType = 'error';
          return;
        }
        if (this.formSetor.modoCidr === 'capacidade') {
          const ipBase = (this.formSetor.ip_base || '').trim();
          if (!ipBase) {
            this.setorFeedback = 'Informe o IP base da rede (ex.: 192.168.10.0) ou desative o cadastro de faixa CIDR.';
            this.setorFeedbackType = 'error';
            return;
          }
          dados.ip_base = ipBase;
          dados.quantidade_dispositivos = Number(this.formSetor.quantidade_dispositivos);
        } else {
          const cidr = (this.formSetor.cidr_block || '').trim();
          if (!cidr) {
            this.setorFeedback = 'Informe o bloco CIDR (ex.: 192.168.10.0/26) ou desative o cadastro de faixa CIDR.';
            this.setorFeedbackType = 'error';
            return;
          }
          dados.cidr_block = cidr;
        }
      } else if (this.formSetor.id_setor) {
        dados.limpar_cidr = true;
      }

      this.savingSetor = true;
      try {
        let salvo;
        if (this.formSetor.id_setor) {
          salvo = await this.controller.atualizarSetor(this.formSetor.id_setor, dados);
        } else {
          salvo = await this.controller.criarSetor(dados);
        }

        const msgHosts = salvo.total_hosts ? ` · ${salvo.total_hosts} host(s) vinculado(s)` : '';
        this.setorFeedback = `Setor "${salvo.nome}" salvo com sucesso${msgHosts}.`;
        this.setorFeedbackType = 'success';

        await Promise.all([this.carregarSetores(), this.carregarHostsDisponiveis()]);
        this.cancelarEdicao();
      } catch (err) {
        this.setorFeedback = `Erro: ${err.message}`;
        this.setorFeedbackType = 'error';
      } finally {
        this.savingSetor = false;
      }
    },
    // ====== Domínios Bloqueados ======
    async carregarDominios() {
      this.dominios = await this.controller.getDominiosBloqueados();
    },
    async adicionarDominio() {
      this.dominioFeedback = '';
      if (!this.formDominio.dominio.trim()) {
        this.dominioFeedback = 'Informe um domínio válido (ex.: facebook.com).';
        this.dominioFeedbackType = 'error';
        return;
      }
      this.savingDominio = true;
      try {
        const criado = await this.controller.criarDominioBloqueado({
          dominio: this.formDominio.dominio.trim(),
          motivo: (this.formDominio.motivo || '').trim() || null,
          id_setor: this.formDominio.id_setor === '' ? null : Number(this.formDominio.id_setor)
        });
        this.dominioFeedback = `Domínio "${criado.dominio}" adicionado à lista de bloqueio.`;
        this.dominioFeedbackType = 'success';
        this.formDominio = { dominio: '', id_setor: '', motivo: '' };
        await this.carregarDominios();
      } catch (err) {
        this.dominioFeedback = `Erro: ${err.message}`;
        this.dominioFeedbackType = 'error';
      } finally {
        this.savingDominio = false;
      }
    },
    async toggleDominio(dom) {
      this.dominioFeedback = '';
      try {
        await this.controller.atualizarDominioBloqueado(dom.id_dominio, { ativo: !dom.ativo });
        await this.carregarDominios();
      } catch (err) {
        this.dominioFeedback = `Erro: ${err.message}`;
        this.dominioFeedbackType = 'error';
      }
    },
    async removerDominio(dom) {
      this.dominioFeedback = '';
      try {
        await this.controller.removerDominioBloqueado(dom.id_dominio);
        this.dominioFeedback = `Domínio "${dom.dominio}" removido da lista de bloqueio.`;
        this.dominioFeedbackType = 'success';
        await this.carregarDominios();
      } catch (err) {
        this.dominioFeedback = `Erro: ${err.message}`;
        this.dominioFeedbackType = 'error';
      }
    },
    // ====== Instaladores MSI ======
    abrirAbaInstaladores() {
      this.activeTab = 'instaladores';
      this.carregarInstaladores();
    },
    async carregarInstaladores() {
      try {
        this.instaladoresInfo = await this.controller.getInstaladoresDisponiveis();
      } catch (err) {
        this.downloadFeedback = `Erro ao consultar instaladores: ${err.message}`;
        this.downloadFeedbackType = 'error';
      }
    },
    async baixarMsi(tipo) {
      this.downloadingMsi = tipo;
      this.downloadFeedback = '';
      try {
        const externalUrl = this.instaladoresInfo?.instaladores?.[tipo]?.external_url || null;
        const filename = await this.controller.baixarInstaladorMsi(tipo, externalUrl);
        this.downloadFeedback = `Download de "${filename}" iniciado.`;
        this.downloadFeedbackType = 'success';
      } catch (err) {
        this.downloadFeedback = `Falha no download: ${err.message}`;
        this.downloadFeedbackType = 'error';
      } finally {
        this.downloadingMsi = '';
      }
    },
    async copiarTexto(texto, rotulo) {
      try {
        await navigator.clipboard.writeText(texto);
        this.downloadFeedback = `${rotulo} copiado(a) para a área de transferência.`;
        this.downloadFeedbackType = 'success';
      } catch (_) {
        this.downloadFeedback = `Não foi possível copiar automaticamente. Valor: ${texto}`;
        this.downloadFeedbackType = 'error';
      }
    },
    async rotacionarChaveOrg() {
      this.rotacionandoChave = true;
      this.downloadFeedback = '';
      try {
        const res = await this.controller.rotacionarChaveOrganizacao();
        this.ultimaChaveOrg = res.enrollment_key;
        try {
          sessionStorage.setItem('insightutil_new_enrollment_key', res.enrollment_key);
        } catch (_) {}
        this.downloadFeedback = 'Nova Chave de Vínculo gerada! Copie e utilize no InsightUtil-Agente.msi para vincular hosts à sua tutela.';
        this.downloadFeedbackType = 'success';
        await this.carregarInstaladores();
        if (this.podeGerenciarUsuarios) await this.carregarEquipe();
      } catch (err) {
        this.downloadFeedback = `Erro ao rotacionar chave: ${err.message}`;
        this.downloadFeedbackType = 'error';
      } finally {
        this.rotacionandoChave = false;
      }
    },
    // ====== Usuários & Equipe ======
    abrirAbaEquipe() {
      this.activeTab = 'equipe';
      this.carregarEquipe();
    },
    async carregarEquipe() {
      try {
        const [org, lista] = await Promise.all([
          this.controller.getMinhaOrganizacao(),
          this.controller.getUsuarios()
        ]);
        this.minhaOrg = org;
        this.usuarios = Array.isArray(lista) ? lista : [];
      } catch (err) {
        this.equipeFeedback = `Erro ao carregar equipe: ${err.message}`;
        this.equipeFeedbackType = 'error';
      }
    },
    async criarUsuarioEquipe() {
      this.equipeFeedback = '';
      if (!this.formUsuario.nome.trim() || !this.formUsuario.email.trim() || this.formUsuario.senha.length < 8) {
        this.equipeFeedback = 'Preencha nome, e-mail válido e senha forte (mínimo 8 caracteres, letras e números).';
        this.equipeFeedbackType = 'error';
        return;
      }
      this.savingUsuario = true;
      try {
        const criado = await this.controller.criarSubUsuario(this.formUsuario);
        this.equipeFeedback = `Usuário "${criado.nome}" (${criado.papel}) criado sob sua organização.`;
        this.equipeFeedbackType = 'success';
        this.formUsuario = { nome: '', email: '', senha: '', papel: 'operador' };
        await this.carregarEquipe();
      } catch (err) {
        this.equipeFeedback = `Erro: ${err.message}`;
        this.equipeFeedbackType = 'error';
      } finally {
        this.savingUsuario = false;
      }
    },
    async alterarPapelUsuario(u, novoPapel) {
      this.equipeFeedback = '';
      try {
        await this.controller.atualizarSubUsuario(u.id_user, { papel: novoPapel });
        this.equipeFeedback = `Papel de ${u.nome} atualizado para ${novoPapel}.`;
        this.equipeFeedbackType = 'success';
        await this.carregarEquipe();
      } catch (err) {
        this.equipeFeedback = `Erro: ${err.message}`;
        this.equipeFeedbackType = 'error';
      }
    },
    async toggleAtivoUsuario(u) {
      this.equipeFeedback = '';
      try {
        await this.controller.atualizarSubUsuario(u.id_user, { ativo: !u.ativo });
        await this.carregarEquipe();
      } catch (err) {
        this.equipeFeedback = `Erro: ${err.message}`;
        this.equipeFeedbackType = 'error';
      }
    },
    // ====== LGPD & Privacidade ======
    _aplicarRespostaAuditoriaLgpd(resp) {
      if (Array.isArray(resp)) {
        this.auditTotal = resp.length;
        this.auditTotalPages = Math.max(Math.ceil(resp.length / this.auditPageSize), 1);
        this.auditPage = Math.min(this.auditPage, this.auditTotalPages);
        const start = (this.auditPage - 1) * this.auditPageSize;
        this.auditoriaLogs = resp.slice(start, start + this.auditPageSize);
      } else if (resp && Array.isArray(resp.items)) {
        this.auditoriaLogs = resp.items;
        this.auditTotal = Number(resp.total) || 0;
        this.auditPage = Number(resp.page) || 1;
        this.auditTotalPages = Math.max(Number(resp.total_pages) || 1, 1);
      } else {
        this.auditoriaLogs = [];
        this.auditTotal = 0;
        this.auditTotalPages = 1;
      }
    },
    abrirAbaLgpd() {
      this.activeTab = 'lgpd';
      this.auditPage = 1;
      this.carregarDadosLgpd();
    },
    async carregarDadosLgpd() {
      this.loadingAuditLgpd = true;
      try {
        const [pol, logs] = await Promise.all([
          this.controller.getPoliticaLgpd(),
          this.controller.getAuditoriaLgpd(this.auditPage, this.auditPageSize)
        ]);
        this.politicaLgpd = pol;
        this._aplicarRespostaAuditoriaLgpd(logs);
      } catch (err) {
        this.lgpdFeedback = `Erro ao carregar dados LGPD: ${err.message}`;
        this.lgpdFeedbackType = 'error';
      } finally {
        this.loadingAuditLgpd = false;
      }
    },
    async irParaPaginaAuditoriaLgpd(pagina) {
      const alvo = Math.max(1, Math.min(pagina, this.auditTotalPages));
      if (alvo === this.auditPage) return;
      this.loadingAuditLgpd = true;
      try {
        const logs = await this.controller.getAuditoriaLgpd(alvo, this.auditPageSize);
        this._aplicarRespostaAuditoriaLgpd(logs);
      } catch (err) {
        this.lgpdFeedback = `Erro ao paginar auditoria: ${err.message}`;
        this.lgpdFeedbackType = 'error';
      } finally {
        this.loadingAuditLgpd = false;
      }
    },
    async baixarMeusDadosLgpd() {
      this.lgpdFeedback = '';
      try {
        const dados = await this.controller.exportarMeusDadosLgpd();
        const blob = new Blob([JSON.stringify(dados, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `insightutil-meus-dados-lgpd-${Date.now()}.json`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        this.lgpdFeedback = 'Exportação de dados pessoais concluída (Art. 18 da LGPD).';
        this.lgpdFeedbackType = 'success';
      } catch (err) {
        this.lgpdFeedback = `Erro ao exportar dados: ${err.message}`;
        this.lgpdFeedbackType = 'error';
      }
    },
    async encerrarTodasSessoes() {
      if (!confirm('Deseja encerrar todas as sessões ativas da sua conta em todos os dispositivos?')) return;
      await auth.logoutAll();
      this.$router.push('/login');
    },
    async solicitarAnonimizacaoConta() {
      if (!confirm('ATENÇÃO (LGPD Art. 18, VI): Seus dados pessoais serão anonimizados irreversivelmente e sua conta será desativada. Deseja continuar?')) {
        return;
      }
      try {
        await this.controller.anonimizarMinhaContaLgpd();
        await auth.logout();
        this.$router.push('/login');
      } catch (err) {
        this.lgpdFeedback = `Erro ao anonimizar conta: ${err.message}`;
        this.lgpdFeedbackType = 'error';
      }
    },
    formatDateBr(iso) {
      if (!iso) return '—';
      return new Date(iso).toLocaleString('pt-BR');
    }
  }
};
</script>

<style scoped>
.settings-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-20);
}

.section-title {
  margin-bottom: var(--space-4);
}

.settings-tabs {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-12);
}

.settings-tab {
  text-align: left;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-14) var(--space-16);
}

.settings-tab.active {
  background-color: var(--lime-bg);
  border-color: var(--lime-border);
}

.tab-code {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: var(--fw-bold);
  color: var(--lime-400);
}

.tab-title {
  font-size: var(--fs-card-title);
  color: var(--text-primary);
}

.tab-desc {
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.settings-grid {
  display: grid;
  gap: var(--space-16);
}

.settings-card {
  padding: var(--space-20);
}

.card-top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
  padding-bottom: var(--space-10);
  margin-bottom: var(--space-12);
  border-bottom: 1px solid var(--border-subtle);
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

.settings-card-title.no-margin {
  margin-bottom: 0;
  padding-bottom: 0;
  border-bottom: none;
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-16);
  padding: var(--space-12) 0;
  border-bottom: 1px solid var(--border-subtle);
  flex-wrap: wrap;
}

.setting-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.cidr-switch-item {
  border-top: 1px solid var(--border-subtle);
  border-bottom: none;
  padding: var(--space-12) 0 var(--space-4);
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

.api-url-row {
  display: flex;
  align-items: center;
  gap: var(--space-8);
  flex-wrap: wrap;
  flex: 1;
  justify-content: flex-end;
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
  inset: 0;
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
  max-width: 360px;
}

.full-input,
.setting-input.full-input {
  width: 100%;
  max-width: none;
}

.settings-actions {
  display: flex;
  gap: var(--space-10);
  flex-wrap: wrap;
}

.setores-manager {
  display: flex;
  flex-direction: column;
  gap: var(--space-18);
}

.setores-list-wrapper {
  display: flex;
  flex-direction: column;
  gap: var(--space-10);
  padding-top: var(--space-14);
  border-top: 1px solid var(--border-subtle);
}

.setores-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-8);
  max-height: 360px;
  overflow-y: auto;
}

.domains-list {
  margin-top: var(--space-14);
}

.setor-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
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
  flex-wrap: wrap;
}

.setor-name {
  font-family: var(--font-mono);
  font-size: var(--fs-body);
  color: var(--text-primary);
}

.hosts-count-pill {
  font-family: var(--font-mono);
  font-size: 11px;
  padding: 2px 7px;
  border-radius: var(--radius-chip);
  background-color: var(--bg-chip);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
}

.setor-desc {
  font-size: var(--fs-kpi-sub);
  color: var(--text-secondary);
}

.cidr-range-meta {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--text-muted);
}

.setor-actions {
  display: flex;
  gap: var(--space-6);
  flex-wrap: wrap;
}

.setor-form,
.domain-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-12);
}

.top-form {
  padding: var(--space-14);
  border-radius: var(--radius-control);
  background-color: var(--bg-panel);
  border: 1px solid var(--border-subtle);
}

.blocklist-intro {
  margin-bottom: var(--space-12);
}

.form-title {
  font-family: var(--font-mono);
  font-size: var(--fs-section-head);
  font-weight: var(--fw-bold);
  color: var(--lime-400);
  letter-spacing: var(--ls-wide);
}

.form-two-cols {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-12);
}

.form-three-cols {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-12);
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

.cidr-panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-12);
  padding: var(--space-14);
  border-radius: var(--radius-control);
  background-color: var(--bg-card);
  border: 1px solid var(--border-card);
}

.cidr-preview-box {
  padding: var(--space-12) var(--space-14);
  border-radius: var(--radius-control);
  background-color: var(--bg-code);
  border: 1px solid var(--lime-border);
  display: flex;
  flex-direction: column;
  gap: var(--space-10);
}

.cidr-preview-title {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: var(--fw-bold);
  color: var(--lime-400);
}

.cidr-preview-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: var(--space-10);
}

.cp-k {
  display: block;
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--text-muted);
  text-transform: uppercase;
}

.cp-v {
  font-family: var(--font-mono);
  font-size: 13px;
  color: var(--text-primary);
}

.cp-v.accent {
  color: var(--lime-400);
}

.cidr-error {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--crit-text);
}

.feedback-box {
  padding: var(--space-10) var(--space-14);
  border-radius: var(--radius-control);
  font-size: var(--fs-body);
}

.feedback-box.success {
  background-color: var(--lime-bg);
  border: 1px solid var(--lime-border);
  color: var(--lime-400);
}

.feedback-box.error {
  background-color: var(--crit-bg);
  border: 1px solid var(--crit-border);
  color: var(--crit-text);
}

.empty-inline {
  padding: var(--space-14);
  border-radius: var(--radius-control);
  border: 1px dashed var(--border-subtle);
  color: var(--text-secondary);
  font-size: var(--fs-kpi-sub);
  text-align: center;
}

.form-actions {
  display: flex;
  gap: var(--space-8);
  flex-wrap: wrap;
}

.msi-card {
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
}

.theme-toggle-control {
  display: inline-flex;
  align-items: center;
  gap: var(--space-10);
  flex-shrink: 0;
}

.theme-status-label {
  font-family: var(--font-mono);
  font-size: var(--fs-badge);
  font-weight: var(--fw-bold);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--lime-400);
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background-color: var(--lime-bg);
  border: 1px solid var(--lime-border);
}

.audit-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
}

.pagination-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
  margin-top: var(--space-16);
  padding-top: var(--space-12);
  border-top: 1px solid var(--border-subtle);
}

.pagination-pages {
  display: flex;
  gap: var(--space-6);
  flex-wrap: wrap;
}

.hosts-picker-block {
  display: flex;
  flex-direction: column;
  gap: var(--space-10);
  margin: var(--space-12) 0;
}

.hosts-picker-header {
  display: flex;
  align-items: center;
  gap: var(--space-12);
  flex-wrap: wrap;
}

.hosts-picker-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  max-height: 240px;
  overflow-y: auto;
  padding: var(--space-10);
  border-radius: var(--radius-control);
  border: 1px solid var(--border-subtle);
  background-color: var(--bg-panel);
}

.host-pick-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-10);
  padding: 8px 10px;
  border-radius: var(--radius-chip);
  border: 1px solid transparent;
  cursor: pointer;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.host-pick-row:hover {
  background-color: var(--bg-card-hover);
}

.host-pick-row.checked {
  background-color: var(--lime-bg);
  border-color: var(--lime-border);
}

.host-pick-info {
  display: flex;
  align-items: center;
  gap: var(--space-8);
  flex-wrap: wrap;
  flex: 1;
  font-size: 13px;
}
</style>
