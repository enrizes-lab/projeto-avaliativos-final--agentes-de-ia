"""
Inicializador Unificado: Sobe o SaaS Base (Porta 8000) e o Agente de IA (Porta 8001)
juntos em um ÚNICO terminal com um único comando!
"""
import os
import sys
import threading
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "api-saas"))
sys.path.insert(0, os.path.join(BASE_DIR, "saas-agent"))

import uvicorn
import iniciar_saas
from app.main import app as saas_app
from api.server import app as agent_app

# 1. Cria tabelas e insere dados de seed no banco SQLite local
iniciar_saas.inicializar_banco_e_seeds()

# 2. Configura os servidores Uvicorn
config_saas = uvicorn.Config(saas_app, host="0.0.0.0", port=8000, log_level="warning")
server_saas = uvicorn.Server(config_saas)

config_agent = uvicorn.Config(agent_app, host="0.0.0.0", port=8001, log_level="info")
server_agent = uvicorn.Server(config_agent)

def run_saas():
    server_saas.run()

def run_agent():
    server_agent.run()

# 3. Dispara ambos os servidores em threads paralelas
t1 = threading.Thread(target=run_saas, daemon=True)
t2 = threading.Thread(target=run_agent, daemon=True)

t1.start()
t2.start()

# Aguarda inicialização dos sockets
time.sleep(1.5)

print("\n" + "═" * 74)
print(" 🚀 SISTEMA COMPLETO INICIALIZADO COM SUCESSO (UM ÚNICO TERMINAL)!")
print("═" * 74)
print(" 🏢 1. SaaS Base (Banco + API):   http://localhost:8000 (Swagger: /docs)")
print(" 🤖 2. Agente de IA (Painel Web): http://localhost:8001")
print(" 📑 3. Agente Swagger:            http://localhost:8001/docs")
print("═" * 74)
print(" 👉 Abra no navegador: http://localhost:8001")
print(" 🛑 Pressione Ctrl+C para encerrar ambos os servidores.")
print("═" * 74 + "\n")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\n🛑 Encerrando ambos os serviços...")
    server_saas.should_exit = True
    server_agent.should_exit = True
    sys.exit(0)
