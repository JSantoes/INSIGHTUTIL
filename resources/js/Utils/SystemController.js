// SystemController.js - Controller para gerenciar dados do sistema
// Adaptado para a arquitetura baseada em agentes (v0.2+).
// - Hosts são descobertos via /api/v1/hosts/
// - Métricas atuais via /api/v1/metricas/ultimas/{id_host}
// - Histórico via /api/v1/metricas/host/{id_host}

// Padrão vazio = URL relativa.
// Em dev, o proxy do Vite encaminha /api -> http://localhost:8000.
// Em prod, um reverse proxy (nginx) faz o mesmo.
// Se o usuário definir uma URL absoluta nas Settings, ela tem precedência.
import auth from './auth';

const DEFAULT_API_URL = '';

class SystemController {
  constructor() {
    this.apiUrl = this.getApiUrl();
  }

  // Sempre relê a URL das Settings (pode mudar em runtime)
  getApiUrl() {
    try {
      const settings = localStorage.getItem('insightutil_settings');
      if (settings) {
        const parsed = JSON.parse(settings);
        if (parsed.apiUrl) {
          return parsed.apiUrl.replace(/\/$/, '');
        }
      }
    } catch (_) {
      // ignore parse errors
    }
    return DEFAULT_API_URL;
  }

  // Helper de fetch com timeout implícito do navegador + tratamento único
  async _get(path) {
    const url = `${this.getApiUrl()}${path}`;
    const resp = await auth.apiFetch(url);
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status} em ${path}`);
    }
    return await resp.json();
  }

  // =============================================================
  // HOSTS (AGENTES REGISTRADOS)
  // =============================================================

  /**
   * Lista todos os agentes (hosts) cadastrados no backend.
   * Retorna [] em caso de erro (ex.: backend offline).
   */
  async getHosts() {
    try {
      return await this._get('/api/v1/hosts/');
    } catch (error) {
      console.error('Erro ao buscar hosts:', error);
      return [];
    }
  }

  /** Dados cadastrais de um host específico. */
  async getHost(idHost) {
    return await this._get(`/api/v1/hosts/${idHost}`);
  }

  /**
   * Retorna a topologia completa em tempo real (Core -> Setores -> Hosts)
   * com estado dos enlaces WebSocket e telemetria bidirecional de rede.
   */
  async getTopologia() {
    return await this._get('/api/v1/hosts/topologia');
  }

  // =============================================================
  // MÉTRICAS
  // =============================================================

  /**
   * Retorna as métricas mais recentes de cada tipo para um host.
   * Formato: { id_host, metricas: { cpu_uso: {...}, ram_uso: {...}, ... } }
   * Retorna objeto vazio em caso de erro ou sem dados.
   */
  async getLatestMetrics(idHost) {
    try {
      return await this._get(`/api/v1/metricas/ultimas/${idHost}`);
    } catch (error) {
      console.error(`Erro ao buscar métricas do host ${idHost}:`, error);
      return { id_host: idHost, metricas: {} };
    }
  }

  /**
   * Histórico de métricas de um host.
   * Retorna lista ordenada (mais recente primeiro).
   */
  async getMetricHistory(idHost, limit = 100) {
    try {
      return await this._get(`/api/v1/metricas/host/${idHost}?limit=${limit}`);
    } catch (error) {
      console.error(`Erro ao buscar histórico do host ${idHost}:`, error);
      return [];
    }
  }

  // =============================================================
  // AGREGADO PARA O DASHBOARD
  // =============================================================

  /**
   * Busca hosts + últimas métricas de cada um.
   * Retorna: { hosts: [{ ...host, metricas: {...}, status: 'online'|'offline'|'unknown' }] }
   */
  async getAllSystemData() {
    const hosts = await this.getHosts();

    // Para cada host, busca suas métricas mais recentes em paralelo
    const hostsComMetricas = await Promise.all(
      hosts.map(async (host) => {
        const latest = await this.getLatestMetrics(host.id_host);
        const metricas = latest.metricas || {};

        // Prefere o status em tempo real resolvido pelo backend (considera desconexão imediata do WebSocket)
        let status = latest.status || 'unknown';
        if (!latest.status) {
          const ts = this._ultimaColeta(metricas);
          if (ts) {
            const diffMs = Date.now() - new Date(ts).getTime();
            if (diffMs < 15000) status = 'online';
            else if (diffMs < 60000) status = 'warning';
            else status = 'offline';
          }
        }

        return { ...host, metricas, status, ws_conectado: Boolean(latest.ws_conectado) };
      })
    );

    return { hosts: hostsComMetricas };
  }

  _ultimaColeta(metricas) {
    let maisRecente = null;
    for (const chave of Object.keys(metricas)) {
      const ts = metricas[chave]?.data_coleta;
      if (ts && (!maisRecente || new Date(ts) > new Date(maisRecente))) {
        maisRecente = ts;
      }
    }
    return maisRecente;
  }

  // =============================================================
  // SETORES
  // =============================================================

  async getSetores() {
    try {
      return await this._get('/api/v1/setores/');
    } catch (error) {
      console.error('Erro ao buscar setores:', error);
      return [];
    }
  }

  async criarSetor(dados) {
    const url = `${this.getApiUrl()}/api/v1/setores/`;
    const resp = await auth.apiFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async atualizarSetor(idSetor, dados) {
    const url = `${this.getApiUrl()}/api/v1/setores/${idSetor}`;
    const resp = await auth.apiFetch(url, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async atribuirSetor(idHost, idSetor) {
    const url = `${this.getApiUrl()}/api/v1/hosts/${idHost}/setor`;
    const resp = await auth.apiFetch(url, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id_setor: idSetor })
    });
    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async getMetricasSetor(idSetor, desde, bucket = '5 minutes') {
    try {
      const url = `/api/v1/metricas/setor/${idSetor}?desde=${encodeURIComponent(desde)}&bucket=${encodeURIComponent(bucket)}`;
      return await this._get(url);
    } catch (error) {
      console.error(`Erro ao buscar métricas do setor ${idSetor}:`, error);
      return [];
    }
  }

  async calcularCidrSetor(dados) {
    const url = `${this.getApiUrl()}/api/v1/setores/calcular-cidr`;
    const resp = await auth.apiFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async sincronizarHostsSetor(idSetor) {
    const url = `${this.getApiUrl()}/api/v1/setores/${idSetor}/sincronizar-hosts`;
    const resp = await auth.apiFetch(url, { method: 'POST' });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  // =============================================================
  // ALERTAS E NOTIFICAÇÕES
  // =============================================================

  async getAlertasResumo() {
    try {
      return await this._get('/api/v1/alertas/resumo');
    } catch (error) {
      console.error('Erro ao buscar resumo de alertas:', error);
      return { total_ativos: 0, criticos: 0, avisos: 0, info: 0, nao_lidos: 0, recentes: [] };
    }
  }

  async getAlertas(params = {}) {
    const qs = new URLSearchParams();
    if (params.status) qs.set('status', params.status);
    if (params.nivel) qs.set('nivel', params.nivel);
    if (params.id_host) qs.set('id_host', String(params.id_host));
    if (params.id_setor) qs.set('id_setor', String(params.id_setor));
    if (params.limit) qs.set('limit', String(params.limit));
    const query = qs.toString() ? `?${qs.toString()}` : '';
    return await this._get(`/api/v1/alertas/${query}`);
  }

  async atualizarStatusAlerta(idAlerta, status) {
    const url = `${this.getApiUrl()}/api/v1/alertas/${idAlerta}/status`;
    const resp = await auth.apiFetch(url, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status })
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async marcarAlertaLido(idAlerta) {
    const url = `${this.getApiUrl()}/api/v1/alertas/${idAlerta}/ler`;
    const resp = await auth.apiFetch(url, { method: 'POST' });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async marcarTodosAlertasLidos() {
    const url = `${this.getApiUrl()}/api/v1/alertas/ler-todos`;
    const resp = await auth.apiFetch(url, { method: 'POST' });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async getAlertasLimiares() {
    return await this._get('/api/v1/alertas/limiares');
  }

  async atualizarAlertasLimiares(dados) {
    const url = `${this.getApiUrl()}/api/v1/alertas/limiares`;
    const resp = await auth.apiFetch(url, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async testarConexaoBackend(apiUrlOverride = null) {
    const base =
      apiUrlOverride !== null && apiUrlOverride !== undefined
        ? String(apiUrlOverride).trim().replace(/\/$/, '')
        : this.getApiUrl();
    const resp = await auth.apiFetch(`${base}/api/v1/alertas/limiares`);
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  // =============================================================
  // DOMÍNIOS BLOQUEADOS
  // =============================================================

  async getDominiosBloqueados(params = {}) {
    const qs = new URLSearchParams();
    if (params.ativo !== undefined && params.ativo !== null && params.ativo !== '') {
      qs.set('ativo', String(params.ativo));
    }
    if (params.id_setor) qs.set('id_setor', String(params.id_setor));
    const query = qs.toString() ? `?${qs.toString()}` : '';
    try {
      return await this._get(`/api/v1/dominios-bloqueados/${query}`);
    } catch (error) {
      console.error('Erro ao buscar domínios bloqueados:', error);
      return [];
    }
  }

  async criarDominioBloqueado(dados) {
    const url = `${this.getApiUrl()}/api/v1/dominios-bloqueados/`;
    const resp = await auth.apiFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async atualizarDominioBloqueado(idDominio, dados) {
    const url = `${this.getApiUrl()}/api/v1/dominios-bloqueados/${idDominio}`;
    const resp = await auth.apiFetch(url, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async removerDominioBloqueado(idDominio) {
    const url = `${this.getApiUrl()}/api/v1/dominios-bloqueados/${idDominio}`;
    const resp = await auth.apiFetch(url, { method: 'DELETE' });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return true;
  }

  // =============================================================
  // RELATÓRIOS
  // =============================================================

  _buildReportQuery(params = {}) {
    const qs = new URLSearchParams();
    if (params.periodo) qs.set('periodo', params.periodo);
    if (params.desde) qs.set('desde', params.desde);
    if (params.ate) qs.set('ate', params.ate);
    if (params.id_setor) qs.set('id_setor', String(params.id_setor));
    if (params.somente_offline) qs.set('somente_offline', 'true');
    if (params.gap_segundos) qs.set('gap_segundos', String(params.gap_segundos));
    if (params.ordenar_por) qs.set('ordenar_por', params.ordenar_por);
    if (Array.isArray(params.metricas)) {
      params.metricas.forEach(m => qs.append('metricas', m));
    }
    return qs.toString() ? `?${qs.toString()}` : '';
  }

  async getRelatorioInfraestrutura(params = {}) {
    return await this._get(`/api/v1/relatorios/infraestrutura${this._buildReportQuery(params)}`);
  }

  async getRelatorioRede(params = {}) {
    return await this._get(`/api/v1/relatorios/rede${this._buildReportQuery(params)}`);
  }

  async getRelatorioSetores(params = {}) {
    return await this._get(`/api/v1/relatorios/setores${this._buildReportQuery(params)}`);
  }

  // =============================================================
  // DOWNLOADS DE INSTALADORES (.MSI)
  // =============================================================

  async getInstaladoresDisponiveis() {
    return await this._get('/api/v1/downloads/disponiveis');
  }

  async baixarInstaladorMsi(tipo = 'agente', externalUrl = null) {
    const filename = tipo === 'setup' ? 'InsightUtil-Setup.msi' : 'InsightUtil-Agente.msi';
    let targetExternalUrl = externalUrl;

    if (!targetExternalUrl) {
      const info = await this.getInstaladoresDisponiveis();
      const item = info?.instaladores?.[tipo];
      if (!item || !item.disponivel) {
        const envVar = tipo === 'setup' ? 'SETUP_MSI_DOWNLOAD_URL' : 'AGENT_MSI_DOWNLOAD_URL';
        throw new Error(
          `O arquivo "${filename}" ainda não está disponível para download nesta instância. ` +
          `Publique os MSIs (ex.: GitHub Releases) e defina ${envVar} nas variáveis de ambiente do Render.`
        );
      }
      targetExternalUrl = item.external_url || null;
    }

    if (targetExternalUrl) {
      const a = document.createElement('a');
      a.href = targetExternalUrl;
      a.download = filename;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      document.body.appendChild(a);
      a.click();
      a.remove();
      return filename;
    }

    const endpoint = tipo === 'setup' ? '/api/v1/downloads/setup-msi' : '/api/v1/downloads/agente-msi';
    const url = `${this.getApiUrl()}${endpoint}`;
    const resp = await auth.apiFetch(url);
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    const blob = await resp.blob();
    const objUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = objUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(objUrl);
    return filename;
  }

  // =============================================================
  // USUÁRIOS, EQUIPE & CHAVE DE TUTELA DA ORGANIZAÇÃO
  // =============================================================

  async getMinhaOrganizacao() {
    return await this._get('/api/v1/usuarios/organizacao');
  }

  async rotacionarChaveOrganizacao() {
    const url = `${this.getApiUrl()}/api/v1/usuarios/organizacao/rotacionar-chave`;
    const resp = await auth.apiFetch(url, { method: 'POST' });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async getUsuarios() {
    return await this._get('/api/v1/usuarios/');
  }

  async criarSubUsuario(dados) {
    const url = `${this.getApiUrl()}/api/v1/usuarios/`;
    const resp = await auth.apiFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      const msg = Array.isArray(err.detail) ? err.detail[0]?.msg : err.detail;
      throw new Error(msg || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  async atualizarSubUsuario(idUser, dados) {
    const url = `${this.getApiUrl()}/api/v1/usuarios/${idUser}`;
    const resp = await auth.apiFetch(url, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dados)
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  // =============================================================
  // LGPD & AUDITORIA
  // =============================================================

  async getPoliticaLgpd() {
    const url = `${this.getApiUrl()}/api/v1/lgpd/politica`;
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    return await resp.json();
  }

  async registrarConsentimentoLgpd(aceito = true) {
    const url = `${this.getApiUrl()}/api/v1/lgpd/consentimento`;
    const resp = await auth.apiFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ aceito, versao_termos: '1.0' })
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    return await resp.json();
  }

  async exportarMeusDadosLgpd() {
    return await this._get('/api/v1/lgpd/meus-dados');
  }

  async getAuditoriaLgpd(page = 1, pageSize = 20) {
    return await this._get(`/api/v1/lgpd/auditoria?page=${page}&page_size=${pageSize}`);
  }

  async anonimizarMinhaContaLgpd() {
    const url = `${this.getApiUrl()}/api/v1/lgpd/minha-conta`;
    const resp = await auth.apiFetch(url, { method: 'DELETE' });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    return await resp.json();
  }

  // =============================================================
  // MÓDULO ORÁCULO (PRÉ-LANÇAMENTO — REMOVÍVEL)
  // =============================================================

  async getOraculoStatus() {
    try {
      return await this._get('/api/v1/oraculo/status');
    } catch (_) {
      return { modulo_ativo: false, usuario_oraculo: false };
    }
  }

  async getOraculoInstancias() {
    return await this._get('/api/v1/oraculo/instancias');
  }

  async getOraculoAuditoria(page = 1, pageSize = 20) {
    return await this._get(`/api/v1/oraculo/auditoria?page=${page}&page_size=${pageSize}`);
  }
}

export default SystemController;