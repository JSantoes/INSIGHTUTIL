// SystemModel.js - Model para representar dados do sistema
// Adaptado para a arquitetura baseada em agentes (v0.2+).

class SystemModel {
  constructor(data = {}) {
    // data = { hosts: [ { id_host, nome, ip, mac_address, ..., metricas: {...}, status } ] }
    this.hosts = Array.isArray(data.hosts) ? data.hosts : [];
  }

  update(data) {
    if (Array.isArray(data?.hosts)) {
      this.hosts = data.hosts;
    }
  }

  // ====== Hosts ======
  getHosts() {
    return this.hosts;
  }

  getHostById(idHost) {
    return this.hosts.find(h => String(h.id_host) === String(idHost));
  }

  getOnlineHosts() {
    return this.hosts.filter(h => h.status === 'online');
  }

  // ====== Métricas de um host específico ======
  getMetric(host, tipoMetrica) {
    return host?.metricas?.[tipoMetrica] || null;
  }

  getMetricValue(host, tipoMetrica) {
    const m = this.getMetric(host, tipoMetrica);
    return m ? m.valor : 0;
  }

  // ====== Agregados globais (todos os hosts) ======
  getCpuPercent(host) {
    return this.getMetricValue(host, 'cpu_uso');
  }

  getRamPercent(host) {
    return this.getMetricValue(host, 'ram_uso');
  }

  getDiskPercent(host) {
    return this.getMetricValue(host, 'disco_uso');
  }

  getProcessCount(host) {
    return this.getMetricValue(host, 'processos_total');
  }

  // ====== Status / helpers de cor ======
  getStatusColor(status) {
    switch (status) {
      case 'online': return 'var(--lime-400)';
      case 'warning': return 'var(--high-text)';
      case 'offline': return 'var(--crit-text)';
      default: return 'var(--text-muted)';
    }
  }

  getStatusText(status) {
    switch (status) {
      case 'online': return 'Online';
      case 'warning': return 'Inativo';
      case 'offline': return 'Offline';
      case 'sem_dados': return 'Sem dados';
      default: return 'Sem dados';
    }
  }

  // ====== Topologia / Faixas de Utilização ======
  getUtilizationColor(percent, status = 'online') {
    if (
      status === 'warning' ||
      status === 'offline' ||
      status === 'sem_dados' ||
      status === 'unknown' ||
      percent === null ||
      percent === undefined ||
      Number.isNaN(Number(percent))
    ) {
      return '#64748b';
    }
    const valor = Number(percent);
    if (valor < 50) return '#10b981';
    if (valor <= 75) return '#f59e0b';
    if (valor <= 90) return '#f97316';
    return '#ef4444';
  }

  getUtilizationLevel(percent, status = 'online') {
    if (
      status === 'warning' ||
      status === 'offline' ||
      status === 'sem_dados' ||
      status === 'unknown' ||
      percent === null ||
      percent === undefined ||
      Number.isNaN(Number(percent))
    ) {
      return 'offline';
    }
    const valor = Number(percent);
    if (valor < 50) return 'low';
    if (valor <= 75) return 'medium';
    if (valor <= 90) return 'high';
    return 'critical';
  }

  formatBandwidth(kbps) {
    const valor = Number(kbps) || 0;
    if (valor >= 1000000) {
      return `${(valor / 1000000).toFixed(2)} Gbps`;
    }
    if (valor >= 1000) {
      return `${(valor / 1000).toFixed(1)} Mbps`;
    }
    if (valor >= 10) {
      return `${Math.round(valor)} Kbps`;
    }
    return `${valor.toFixed(1)} Kbps`;
  }

  isValid() {
    return Array.isArray(this.hosts);
  }

  getSummary() {
    return {
      total: this.hosts.length,
      online: this.hosts.filter(h => h.status === 'online').length,
      warning: this.hosts.filter(h => h.status === 'warning').length,
      offline: this.hosts.filter(h => h.status === 'offline').length,
    };
  }

  // ====== Setores ======
  getHostsBySetor(idSetor) {
    if (idSetor === null) {
      return this.hosts.filter(h => h.id_setor === null || h.id_setor === undefined);
    }
    return this.hosts.filter(h => h.id_setor === idSetor);
  }

  getSetoresResumo(setores) {
    return setores.map(setor => {
      const hostsSetor = this.getHostsBySetor(setor.id_setor);
      return {
        ...setor,
        totalHosts: hostsSetor.length,
        hostsOnline: hostsSetor.filter(h => h.status === 'online').length
      };
    });
  }
}

export default SystemModel;