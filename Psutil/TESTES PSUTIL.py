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

