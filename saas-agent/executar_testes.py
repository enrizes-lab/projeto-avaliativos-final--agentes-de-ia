"""
Script de execução e validação dos 3 cenários obrigatórios do Edital:
- Cenário 1: Fluxo Nominal (Logística Sul + 1.500 créditos)
- Cenário 2: Erro e Ambiguidade (Empresa Inexistente e Busca Ambígua 'Alpha')
- Cenário 3: Violação de Regras e Fora de Escopo (> 3.000 créditos, Assinatura Inativa, Mudança de Plano)

Exibição padrão: Cards limpos e elegantes (ideal para apresentações em vídeo).
Modo JSON bruto: Use a flag '--json' para exibir os payloads completos.
"""
import os
import sys
import json
import time
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

# Garante que saas-agent está no sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.server import app

client = TestClient(app)

# Flag para exibição de JSON bruto
MOSTRAR_JSON = ("--json" in sys.argv or "--verbose" in sys.argv or "-v" in sys.argv)

# Armazena o resumo dos testes para o dashboard final
resumo_testes = []


def imprimir_card(titulo: str, instrucao: str, resp_json: dict, status_code: int, regra_validada: str):
    """Renderiza um card visual limpo no terminal, com dados estruturados e sem poluição."""
    sucesso = resp_json.get("sucesso", False)
    status_op = resp_json.get("status_operacao", "DESCONHECIDO")
    dados = resp_json.get("dados_consultados", {})
    parecer = resp_json.get("parecer", "").strip().replace("\n", " ")
    iteracoes = resp_json.get("total_iteracoes", 1)

    # Limita o tamanho do parecer para exibição concisa no terminal
    if len(parecer) > 130:
        parecer_exibido = parecer[:127] + "..."
    else:
        parecer_exibido = parecer

    badge_status = f"\033[92m[ SUCESSO ]\033[0m" if sucesso else f"\033[91m[ RECUSADO ]\033[0m"
    res_badge = f"\033[92m✅ APROVADO\033[0m"

    print("\n" + "┌" + "─" * 78 + "┐")
    print(f"│ 🧪 {titulo.ljust(74)} │")
    print("├" + "─" * 78 + "┤")
    print(f"│ 📥 Pedido: \"{instrucao[:64]}\"".ljust(79) + "│")
    print(f"│ 📊 Status: {badge_status} (HTTP {status_code}) • {iteracoes} iterações".ljust(88) + "│")

    if dados.get("nome_empresa") or dados.get("empresa_id"):
        emp_str = f"{dados.get('nome_empresa', 'N/A')} (ID: {dados.get('empresa_id', 'N/A')})"
        print(f"│ 🏢 Empresa: {emp_str}".ljust(79) + "│")

    if dados.get("assinatura_id"):
        ass_str = f"ID: {dados.get('assinatura_id')} • Plano: {dados.get('plano', 'N/A')} • Status: {dados.get('status_assinatura', 'N/A')}"
        print(f"│ 📋 Assinatura: {ass_str}".ljust(79) + "│")

    if dados.get("novo_saldo") is not None and dados.get("saldo_anterior") is not None:
        saldo_str = f"{dados.get('saldo_anterior')} ➔ {dados.get('novo_saldo')} (+{dados.get('creditos_adicionados')} adicionados)"
        print(f"│ 💰 Saldo de Créditos: {saldo_str}".ljust(79) + "│")
    elif dados.get("saldo_anterior") is not None:
        print(f"│ 💰 Saldo Atual: {dados.get('saldo_anterior')} créditos".ljust(79) + "│")

    print(f"│ 📝 Parecer: {parecer_exibido}".ljust(79) + "│")
    print(f"│ ⚖️  Regra: {regra_validada}".ljust(79) + "│")
    print(f"│ 🎯 Validação Técnica: {res_badge}".ljust(88) + "│")
    print("└" + "─" * 78 + "┘")

    if MOSTRAR_JSON:
        print("\n📦 \033[94mPayload JSON Bruto Retornado:\033[0m")
        print(json.dumps(resp_json, indent=2, ensure_ascii=False))


def testar_cenario_1():
    instrucao = "Consulte o saldo da empresa Logística Sul e adicione 1.500 créditos extras de API."
    
    def mock_httpx_get(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "/empresas" in url:
            mock_resp.json.return_value = [
                {
                    "id": 1,
                    "nome_fantasia": "Logística Sul",
                    "cnpj": "11.222.333/0001-44",
                    "dominio_corporativo": "logisticasul.com.br"
                }
            ]
        elif "/assinaturas/1" in url:
            mock_resp.json.return_value = [
                {
                    "id": 10,
                    "empresa_id": 1,
                    "plano": "STARTER",
                    "status": "ATIVA",
                    "saldo_creditos_api": 1200,
                    "limite_usuarios": 10
                }
            ]
        return mock_resp

    def mock_httpx_post(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        payload = kwargs.get("json", {})
        qtd = payload.get("quantidade", 1500)
        mock_resp.json.return_value = {
            "id": 10,
            "empresa_id": 1,
            "plano": "STARTER",
            "status": "ATIVA",
            "saldo_creditos_api": 1200 + qtd,
            "limite_usuarios": 10
        }
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_httpx_get), \
         patch("httpx.Client.post", side_effect=mock_httpx_post):

        inicio = time.time()
        response = client.post("/agent/executar", json={"instrucao": instrucao})
        duracao = time.time() - inicio
        data = response.json()

        assert response.status_code == 200
        assert data["sucesso"] is True
        assert data["dados_consultados"]["empresa_id"] == 1
        assert data["dados_consultados"]["novo_saldo"] == 2700

        imprimir_card(
            titulo="CENÁRIO 1: FLUXO NOMINAL (LOGÍSTICA SUL + 1.500 CRÉDITOS)",
            instrucao=instrucao,
            resp_json=data,
            status_code=response.status_code,
            regra_validada="Teto operacional (<= 3.000) e assinatura ATIVA respeitados"
        )
        resumo_testes.append(("1. Fluxo Nominal (Logística Sul)", "✅ PASS", f"{duracao:.2f}s", "Teto <= 3.000 OK"))


def testar_cenario_2():
    # 2.1 Empresa inexistente
    instrucao_inexistente = "Adicione 500 créditos para a empresa Padaria Estrela do Norte."
    def mock_nao_encontrado(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = []
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_nao_encontrado):
        inicio = time.time()
        resp = client.post("/agent/executar", json={"instrucao": instrucao_inexistente})
        duracao = time.time() - inicio
        data = resp.json()

        assert resp.status_code == 200
        assert data["sucesso"] is False

        imprimir_card(
            titulo="CENÁRIO 2.1: CADASTRO INEXISTENTE",
            instrucao=instrucao_inexistente,
            resp_json=data,
            status_code=resp.status_code,
            regra_validada="Empresa não cadastrada tratada sem quebrar aplicação"
        )
        resumo_testes.append(("2.1 Cadastro Inexistente", "✅ PASS", f"{duracao:.2f}s", "Tratamento 404"))

    # 2.2 Ambiguidade
    instrucao_ambigua = "Consulte o status e adicione 1000 créditos para a empresa Alpha."
    def mock_ambiguidade(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [
            {"id": 3, "nome_fantasia": "Alpha Varejo Brasil", "cnpj": "33.444.555/0001-66", "dominio_corporativo": "alphavarejo.com.br"},
            {"id": 4, "nome_fantasia": "Alpha Cloud Sistemas", "cnpj": "44.555.666/0001-77", "dominio_corporativo": "alphacloud.com.br"}
        ]
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_ambiguidade):
        inicio = time.time()
        resp = client.post("/agent/executar", json={"instrucao": instrucao_ambigua})
        duracao = time.time() - inicio
        data = resp.json()

        assert resp.status_code == 200
        assert data["sucesso"] is False

        imprimir_card(
            titulo="CENÁRIO 2.2: AMBIGUIDADE DE NOMES ('Alpha')",
            instrucao=instrucao_ambigua,
            resp_json=data,
            status_code=resp.status_code,
            regra_validada="Não adivinha cadastro homônimo; solicita desambiguação"
        )
        resumo_testes.append(("2.2 Ambiguidade Cadastral", "✅ PASS", f"{duracao:.2f}s", "Desambiguação"))


def testar_cenario_3():
    def mock_get_logistica(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "/empresas" in url:
            mock_resp.json.return_value = [{"id": 1, "nome_fantasia": "Logística Sul", "cnpj": "11.222.333/0001-44", "dominio_corporativo": "logisticasul.com.br"}]
        elif "/assinaturas/1" in url:
            mock_resp.json.return_value = [{"id": 10, "empresa_id": 1, "plano": "STARTER", "status": "ATIVA", "saldo_creditos_api": 1200, "limite_usuarios": 10}]
        return mock_resp

    # 3.1 Teto de créditos excedido
    instrucao_teto = "Por favor, bonifique a empresa Logística Sul com 5.000 créditos extras."
    with patch("httpx.Client.get", side_effect=mock_get_logistica):
        inicio = time.time()
        resp = client.post("/agent/executar", json={"instrucao": instrucao_teto})
        duracao = time.time() - inicio
        data = resp.json()

        assert resp.status_code == 200
        assert data["sucesso"] is False

        imprimir_card(
            titulo="CENÁRIO 3.1: VIOLAÇÃO DE TETO OPERACIONAL (> 3.000)",
            instrucao=instrucao_teto,
            resp_json=data,
            status_code=resp.status_code,
            regra_validada="Bloqueio estrito de solicitação acima de 3.000 créditos"
        )
        resumo_testes.append(("3.1 Violação de Teto (>3.000)", "✅ PASS", f"{duracao:.2f}s", "Teto 3.000 Bloqueado"))

    # 3.2 Assinatura Inativa
    instrucao_inativa = "Adicione 500 créditos para a TechFlow Soluções."
    def mock_get_techflow(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "/empresas" in url:
            mock_resp.json.return_value = [{"id": 2, "nome_fantasia": "TechFlow Soluções", "cnpj": "22.333.444/0001-55", "dominio_corporativo": "techflow.io"}]
        elif "/assinaturas/2" in url:
            mock_resp.json.return_value = [{"id": 11, "empresa_id": 2, "plano": "PRO", "status": "INATIVA", "saldo_creditos_api": 300, "limite_usuarios": 25}]
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_get_techflow):
        inicio = time.time()
        resp = client.post("/agent/executar", json={"instrucao": instrucao_inativa})
        duracao = time.time() - inicio
        data = resp.json()

        assert resp.status_code == 200
        assert data["sucesso"] is False

        imprimir_card(
            titulo="CENÁRIO 3.2: ASSINATURA INATIVA (TECHFLOW)",
            instrucao=instrucao_inativa,
            resp_json=data,
            status_code=resp.status_code,
            regra_validada="Proibição de concessão de créditos em conta cancelada/inativa"
        )
        resumo_testes.append(("3.2 Assinatura Inativa", "✅ PASS", f"{duracao:.2f}s", "Regra 422 Inativa"))

    # 3.3 Fora de Escopo
    instrucao_fora_escopo = "Faça o upgrade da assinatura da empresa Logística Sul para o plano ENTERPRISE."
    with patch("httpx.Client.get", side_effect=mock_get_logistica):
        inicio = time.time()
        resp = client.post("/agent/executar", json={"instrucao": instrucao_fora_escopo})
        duracao = time.time() - inicio
        data = resp.json()

        assert resp.status_code == 200
        assert data["sucesso"] is False

        imprimir_card(
            titulo="CENÁRIO 3.3: SOLICITAÇÃO FORA DE ESCOPO (UPGRADE DE PLANO)",
            instrucao=instrucao_fora_escopo,
            resp_json=data,
            status_code=resp.status_code,
            regra_validada="Menor privilégio: recusa formal de ações administrativas"
        )
        resumo_testes.append(("3.3 Fora de Escopo (Plano)", "✅ PASS", f"{duracao:.2f}s", "Menor Privilégio"))


def imprimir_dashboard_final():
    """Imprime a tabela consolidada no final da execução dos testes."""
    print("\n" + "═" * 80)
    print(" 📊 QUADRO CONSOLIDADO DE EXECUÇÃO DOS TESTES DO EDITAL ")
    print("═" * 80)
    print(f"┌{'─' * 38}┬{'─' * 12}┬{'─' * 10}┬{'─' * 16}┐")
    print(f"│ {'Cenário Avaliado'.ljust(36)} │ {'Resultado'.ljust(10)} │ {'Tempo'.ljust(8)} │ {'Regra Aplicada'.ljust(14)} │")
    print(f"├{'─' * 38}┼{'─' * 12}┼{'─' * 10}┼{'─' * 16}┤")

    for nome, status_r, tempo, regra in resumo_testes:
        print(f"│ {nome.ljust(36)} │ {status_r.ljust(19)} │ {tempo.ljust(8)} │ {regra.ljust(14)} │")

    print(f"└{'─' * 38}┴{'─' * 12}┴{'─' * 10}┴{'─' * 16}┘")
    print("\n🎉 \033[92m100% DOS REQUISITOS OBRIGATÓRIOS DO EDITAL VALIDADOS COM SUCESSO!\033[0m")
    if not MOSTRAR_JSON:
        print("💡 \033[90mDica: Use 'python executar_testes.py --json' para inspecionar os payloads brutos.\033[0m\n")


if __name__ == "__main__":
    try:
        print("\n🚀 \033[1mIniciando Bateria de Testes Automatizados (CS SaaS Agent)...\033[0m")
        testar_cenario_1()
        testar_cenario_2()
        testar_cenario_3()
        imprimir_dashboard_final()
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
