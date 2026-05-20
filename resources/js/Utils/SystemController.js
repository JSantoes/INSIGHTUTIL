// SystemController.js - Controller para gerenciar dados do sistema
class SystemController {
  constructor() {
    this.apiUrl = this.getApiUrl();
  }

  getApiUrl() {
    const settings = localStorage.getItem('insightutil_settings');
    if (settings) {
      const parsed = JSON.parse(settings);
      return parsed.apiUrl || 'http://localhost:8000';
    }
    return 'http://localhost:8000';
  }

  async getCpuInfo() {
    try {
      const response = await fetch(`${this.apiUrl}/cpu`);
      if (!response.ok) {
        throw new Error('Erro ao buscar informações de CPU');
      }
      return await response.json();
    } catch (error) {
      console.error('Erro ao buscar CPU:', error);
      return {
        percent_total: 0,
        percent_per_core: []
      };
    }
  }

  async getMemoryInfo() {
    try {
      const response = await fetch(`${this.apiUrl}/memory`);
      if (!response.ok) {
        throw new Error('Erro ao buscar informações de memória');
      }
      return await response.json();
    } catch (error) {
      console.error('Erro ao buscar memória:', error);
      return {
        total_gb: 0,
        used_gb: 0,
        available_gb: 0,
        percent: 0
      };
    }
  }

  async getDiskInfo() {
    try {
      const response = await fetch(`${this.apiUrl}/disk`);
      if (!response.ok) {
        throw new Error('Erro ao buscar informações de disco');
      }
      return await response.json();
    } catch (error) {
      console.error('Erro ao buscar disco:', error);
      return [];
    }
  }

  async getNetworkInfo() {
    try {
      const response = await fetch(`${this.apiUrl}/network`);
      if (!response.ok) {
        throw new Error('Erro ao buscar informações de rede');
      }
      return await response.json();
    } catch (error) {
      console.error('Erro ao buscar rede:', error);
      return {
        bytes_sent_gb: 0,
        bytes_recv_gb: 0
      };
    }
  }

  async getProcessCount() {
    try {
      const response = await fetch(`${this.apiUrl}/process_count`);
      if (!response.ok) {
        throw new Error('Erro ao buscar contagem de processos');
      }
      const data = await response.json();
      return data.process_count || 0;
    } catch (error) {
      console.error('Erro ao buscar processos:', error);
      return 0;
    }
  }

  async getAllSystemData() {
    try {
      const [cpu, memory, disks, network, processCount] = await Promise.all([
        this.getCpuInfo(),
        this.getMemoryInfo(),
        this.getDiskInfo(),
        this.getNetworkInfo(),
        this.getProcessCount()
      ]);

      return {
        cpu,
        memory,
        disks,
        network,
        processCount
      };
    } catch (error) {
      console.error('Erro ao buscar todos os dados do sistema:', error);
      return {
        cpu: { percent_total: 0, percent_per_core: [] },
        memory: { total_gb: 0, used_gb: 0, available_gb: 0, percent: 0 },
        disks: [],
        network: { bytes_sent_gb: 0, bytes_recv_gb: 0 },
        processCount: 0
      };
    }
  }
}

export default SystemController;
