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

        // Determina status do agente com base no timestamp da última métrica
        let status = 'unknown';
        const ts = this._ultimaColeta(metricas);
        if (ts) {
          const diffMs = Date.now() - new Date(ts).getTime();
          // Agente envia a cada 4s (v0.2). Considera online se < 30s.
          if (diffMs < 30000) status = 'online';
          else if (diffMs < 120000) status = 'warning';
          else status = 'offline';
        }

        return { ...host, metricas, status };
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
}

export default SystemController;