import requests
import time

url = "http://localhost:8000/api/v1/metricas/ultimas/3"
resposta = requests.get(url)
time = 1000
def testar_endpoint():
    print(f"Iniciando teste para: {url}\n")
    
    try:
        # Marca o tempo inicial
        inicio = time.time()
        
        # Envia a requisição (mude para .get, .put, .delete se precisar)
        resposta = requests.get(url)
        
        # Calcula o tempo de resposta
        tempo_total = (time.time() - inicio) * 1000
        
        # --- VALIDAÇÕES (TESTES) ---
        print(f"[{'SUCESSO' if resposta.status_code == 201 else 'FALHA'}] Status Code: {resposta.status_code}")
        print(f"Tempo de resposta: {tempo_total:.2f}ms")
    except requests.exceptions.RequestException as e:
        print(f"Erro ao conectar no servidor: {e}")