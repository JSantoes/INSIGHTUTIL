#O objetivo desse arquivo é realizar testes para entender como o Psutil funciona 
import psutil as ps

cpu_percent = ps.cpu_percent(interval=1)
print(f"Uso da CPU: {cpu_percent}%")

# Exemplo: Obter o uso da memória
mem_info = ps.virtual_memory()
print(mem_info)
print(f"Memória Total: {mem_info.total / (1024**3):.2f} GB")
print(f"Memória Usada: {mem_info.used / (1024**3):.2f} GB")
print(f"Memória Disponível: {mem_info.available / (1024**3):.2f} GB")

class SystemMonitor:
    """
    Uma classe para monitorar recursos do sistema usando a biblioteca psutil.
    """

    def get_cpu_info(self):
        """
        Retorna informações sobre o uso da CPU.
        
        Retorna:
            dict: Um dicionário com dados de uso da CPU em porcentagem.
        """
        return {
            "percent_total": ps.cpu_percent(interval=1),
            "percent_per_core": ps.cpu_percent(interval=1, percpu=True)
        }

    def get_memory_info(self):
        """
        Retorna informações sobre o uso da memória RAM.
        
        Retorna:
            dict: Um dicionário com dados de memória (em bytes e porcentagem).
        """
        virtual_mem = ps.virtual_memory()
        return {
            "total_gb": round(virtual_mem.total / (1024 ** 3), 2),
            "available_gb": round(virtual_mem.available / (1024 ** 3), 2),
            "used_gb": round(virtual_mem.used / (1024 ** 3), 2),
            "percent": virtual_mem.percent
        }

    def get_disk_info(self):
        """
        Retorna informações sobre o uso do disco.
        
        Retorna:
            dict: Um dicionário com dados de disco para cada partição.
        """
        partitions = []
        for partition in ps.disk_partitions():
            try:
                usage = ps.disk_usage(partition.mountpoint)
                partitions.append({
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "total_gb": round(usage.total / (1024 ** 3), 2),
                    "used_gb": round(usage.used / (1024 ** 3), 2),
                    "free_gb": round(usage.free / (1024 ** 3), 2),
                    "percent": usage.percent
                })
            except OSError:
                continue # Pula partições inacessíveis
        return partitions

    def get_network_info(self):
        """
        Retorna estatísticas de rede.
        
        Retorna:
            dict: Um dicionário com dados de bytes enviados e recebidos.
        """
        net_io = ps.net_io_counters()
        return {
            "bytes_sent_gb": round(net_io.bytes_sent / (1024 ** 3), 2),
            "bytes_recv_gb": round(net_io.bytes_recv / (1024 ** 3), 2)
        }

    def get_process_count(self):
        """
        Retorna o número de processos em execução.
        
        Retorna:
            int: O número total de processos.
        """
        return len(ps.pids())

# Exemplo de uso:
if __name__ == "__main__":
    monitor = SystemMonitor()

    print("--- Informações da CPU ---")
    cpu_data = monitor.get_cpu_info()
    print(f"Uso total da CPU: {cpu_data['percent_total']}%")
    print(f"Uso por núcleo: {cpu_data['percent_per_core']}")
    
    print("\n--- Informações da Memória ---")
    mem_data = monitor.get_memory_info()
    print(f"Memória Total: {mem_data['total_gb']} GB")
    print(f"Memória Usada: {mem_data['used_gb']} GB ({mem_data['percent']}%)")

    print("\n--- Informações de Disco ---")
    disk_data = monitor.get_disk_info()
    for disk in disk_data:
        print(f"Dispositivo: {disk['device']} | Montagem: {disk['mountpoint']}")
        print(f"  Usado: {disk['used_gb']} GB | Livre: {disk['free_gb']} GB | Percentual: {disk['percent']}%")

    print("\n--- Informações de Rede ---")
    net_data = monitor.get_network_info()
    print(f"Bytes enviados: {net_data['bytes_sent_gb']} GB")
    print(f"Bytes recebidos: {net_data['bytes_recv_gb']} GB")
    
    print("\n--- Outras Informações ---")
    print(f"Número de processos em execução: {monitor.get_process_count()}")
