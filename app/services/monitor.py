
import psutil as ps

class SystemMonitor:
    """
    A class to monitor system resources using the psutil library.
    """
    def get_cpu_info(self, interval=1):
        """
        Information about CPU usage.
        Returns:
            dict: A dictionary with CPU usage data in percentage.
        """
        percent_per_core = ps.cpu_percent(interval=1, percpu=True)
        if percent_per_core:
            percent_total = sum(percent_per_core) / len(percent_per_core)
        else:
            percent_total = 0.0
        return {
            "percent_total": percent_total,
            "percent_per_core": percent_per_core
        }

    def get_memory_info(self):
        """
        Returns information about RAM usage.
        Returns:
            dict: A dictionary with memory data (in bytes and percentage).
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
        Returns information about disk usage.
        
        Returns:
            list: A list of dictionaries with disk data for each partition.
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
                continue  # Skip inaccessible partitions
        return partitions

    def get_network_info(self):
        """
        Network statistics.
        Returns:
            dict: A dictionary with sent and received bytes.
        """
        net_io = ps.net_io_counters()
        return {
            "bytes_sent_gb": round(net_io.bytes_sent / (1024 ** 3), 2),
            "bytes_recv_gb": round(net_io.bytes_recv / (1024 ** 3), 2)
        }

    def get_process_count(self):
        """
        The number of running processes.
        Returns:
            int: The total number of processes.
        """
        return len(ps.pids())