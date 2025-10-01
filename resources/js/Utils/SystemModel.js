// SystemModel.js - Model para representar dados do sistema
class SystemModel {
  constructor(data = {}) {
    this.cpu = data.cpu || { percent_total: 0, percent_per_core: [] };
    this.memory = data.memory || { total_gb: 0, used_gb: 0, available_gb: 0, percent: 0 };
    this.disks = data.disks || [];
    this.network = data.network || { bytes_sent_gb: 0, bytes_recv_gb: 0 };
    this.processCount = data.processCount || 0;
  }

  // Getters para CPU
  getCpuPercent() {
    return this.cpu.percent_total;
  }

  getCpuCores() {
    return this.cpu.percent_per_core;
  }

  getCpuStatus() {
    const percent = this.getCpuPercent();
    if (percent < 50) return 'normal';
    if (percent < 75) return 'warning';
    return 'critical';
  }

  // Getters para Memória
  getMemoryPercent() {
    return this.memory.percent;
  }

  getMemoryUsed() {
    return this.memory.used_gb;
  }

  getMemoryTotal() {
    return this.memory.total_gb;
  }

  getMemoryAvailable() {
    return this.memory.available_gb;
  }

  getMemoryStatus() {
    const percent = this.getMemoryPercent();
    if (percent < 70) return 'normal';
    if (percent < 85) return 'warning';
    return 'critical';
  }

  // Getters para Disco
  getDisks() {
    return this.disks;
  }

  getDiskByMountpoint(mountpoint) {
    return this.disks.find(disk => disk.mountpoint === mountpoint);
  }

  // Getters para Rede
  getNetworkSent() {
    return this.network.bytes_sent_gb;
  }

  getNetworkReceived() {
    return this.network.bytes_recv_gb;
  }

  getNetworkTotal() {
    return this.network.bytes_sent_gb + this.network.bytes_recv_gb;
  }

  // Getter para Processos
  getProcessCount() {
    return this.processCount;
  }

  // Método para atualizar dados
  update(data) {
    if (data.cpu) this.cpu = data.cpu;
    if (data.memory) this.memory = data.memory;
    if (data.disks) this.disks = data.disks;
    if (data.network) this.network = data.network;
    if (data.processCount !== undefined) this.processCount = data.processCount;
  }

  // Método para validar dados
  isValid() {
    return this.cpu && this.memory && this.disks && this.network && this.processCount >= 0;
  }

  // Método para obter resumo
  getSummary() {
    return {
      cpuPercent: this.getCpuPercent(),
      cpuStatus: this.getCpuStatus(),
      memoryPercent: this.getMemoryPercent(),
      memoryStatus: this.getMemoryStatus(),
      diskCount: this.disks.length,
      processCount: this.processCount,
      networkTotal: this.getNetworkTotal()
    };
  }
}

export default SystemModel;
