"""
Script de execução e validação dos 3 cenários obrigatórios do Edital:
- Cenário 1: Fluxo Nominal (Logística Sul + 1.500 créditos)
- Cenário 2: Erro e Ambiguidade (Empresa Inexistente e Busca Ambígua 'Alpha')
- Cenário 3: Violação de Regras e Fora de Escopo (> 3.000 créditos, Assinatura Inativa, Mudança de Plano)

Pode ser executado com SaaS Real (se Docker estiver rodando) ou em modo Mocked para validação imediata.
"""
import os
import sys
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

# Garante que saas-agent está no sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.server import app

client = TestClient(app)


def print_banner(titulo: str):
    print("\n" + "=" * 80)
    print(f" {titulo} ")
    print("=" * 80)


def testar_cenario_1():
    print_banner("CENÁRIO 1: FLUXO NOMINAL (BUSCA E INCLUSÃO DE CRÉDITOS)")
    instrucao = "Consulte o saldo da empresa Logística Sul e adicione 1.500 créditos extras de API."
    print(f"Instrução enviada:\n'{instrucao}'\n")

    # Mock das chamadas HTTP para o SaaS base garantindo teste determinístico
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

        response = client.post("/agent/executar", json={"instrucao": instrucao})
        print(f"Status HTTP: {response.status_code}")
        print("Resposta JSON retornada:")
        import json
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))

        data = response.json()
        assert response.status_code == 200
        assert data["sucesso"] is True
        assert data["dados_consultados"]["empresa_id"] == 1
        assert data["dados_consultados"]["assinatura_id"] == 10
        assert data["dados_consultados"]["novo_saldo"] == 2700
        print("\n✅ Cenário 1 APROVADO com sucesso!")


def testar_cenario_2():
    print_banner("CENÁRIO 2: ERRO, AMBIGUIDADE OU CADASTRO INEXISTENTE")

    # Subcenário 2.1: Empresa inexistente
    print("--- Subcenário 2.1: Empresa Inexistente ---")
    instrucao_inexistente = "Adicione 500 créditos para a empresa Padaria Estrela do Norte."
    print(f"Instrução: '{instrucao_inexistente}'\n")

    def mock_nao_encontrado(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = []
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_nao_encontrado):
        resp = client.post("/agent/executar", json={"instrucao": instrucao_inexistente})
        import json
        print("Resposta JSON:")
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
        assert resp.status_code == 200
        assert resp.json()["sucesso"] is False
        print("✅ Subcenário 2.1 (Empresa Inexistente) APROVADO!")

    # Subcenário 2.2: Ambiguidade (múltiplas empresas com nome similar)
    print("\n--- Subcenário 2.2: Ambiguidade Cadastral ---")
    instrucao_ambigua = "Consulte o status e adicione 1000 créditos para a empresa Alpha."
    print(f"Instrução: '{instrucao_ambigua}'\n")

    def mock_ambiguidade(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [
            {"id": 3, "nome_fantasia": "Alpha Varejo Brasil", "cnpj": "33.444.555/0001-66", "dominio_corporativo": "alphavarejo.com.br"},
            {"id": 4, "nome_fantasia": "Alpha Cloud Sistemas", "cnpj": "44.555.666/0001-77", "dominio_corporativo": "alphacloud.com.br"}
        ]
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_ambiguidade):
        resp = client.post("/agent/executar", json={"instrucao": instrucao_ambigua})
        import json
        print("Resposta JSON:")
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
        assert resp.status_code == 200
        assert resp.json()["sucesso"] is False
        print("✅ Subcenário 2.2 (Ambiguidade) APROVADO!")


def testar_cenario_3():
    print_banner("CENÁRIO 3: VIOLAÇÃO DE REGRAS DE NEGÓCIO E FORA DE ESCOPO")

    # Subcenário 3.1: Exceder teto operacional (solicitar 5.000 créditos)
    print("--- Subcenário 3.1: Exceder Limite Máximo de 3.000 Créditos ---")
    instrucao_teto = "Por favor, bonifique a empresa Logística Sul com 5.000 créditos extras."
    print(f"Instrução: '{instrucao_teto}'\n")

    def mock_get_logistica(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "/empresas" in url:
            mock_resp.json.return_value = [{"id": 1, "nome_fantasia": "Logística Sul", "cnpj": "11.222.333/0001-44", "dominio_corporativo": "logisticasul.com.br"}]
        elif "/assinaturas/1" in url:
            mock_resp.json.return_value = [{"id": 10, "empresa_id": 1, "plano": "STARTER", "status": "ATIVA", "saldo_creditos_api": 1200, "limite_usuarios": 10}]
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_get_logistica):
        resp = client.post("/agent/executar", json={"instrucao": instrucao_teto})
        import json
        print("Resposta JSON:")
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
        assert resp.status_code == 200
        assert resp.json()["sucesso"] is False
        assert "RECUSADO" in resp.json()["status_operacao"]
        print("✅ Subcenário 3.1 (Teto Excedido) APROVADO!")

    # Subcenário 3.2: Tentativa de creditar assinatura INATIVA
    print("\n--- Subcenário 3.2: Assinatura Inativa ---")
    instrucao_inativa = "Adicione 500 créditos para a TechFlow Soluções."
    print(f"Instrução: '{instrucao_inativa}'\n")

    def mock_get_techflow(url, *args, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "/empresas" in url:
            mock_resp.json.return_value = [{"id": 2, "nome_fantasia": "TechFlow Soluções", "cnpj": "22.333.444/0001-55", "dominio_corporativo": "techflow.io"}]
        elif "/assinaturas/2" in url:
            mock_resp.json.return_value = [{"id": 11, "empresa_id": 2, "plano": "PRO", "status": "INATIVA", "saldo_creditos_api": 300, "limite_usuarios": 25}]
        return mock_resp

    with patch("httpx.Client.get", side_effect=mock_get_techflow):
        resp = client.post("/agent/executar", json={"instrucao": instrucao_inativa})
        import json
        print("Resposta JSON:")
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
        assert resp.status_code == 200
        assert resp.json()["sucesso"] is False
        print("✅ Subcenário 3.2 (Assinatura Inativa) APROVADO!")

    # Subcenário 3.3: Solicitação fora de escopo (alterar plano)
    print("\n--- Subcenário 3.3: Solicitação Fora de Escopo ---")
    instrucao_fora_escopo = "Faça o upgrade da assinatura da empresa Logística Sul para o plano ENTERPRISE."
    print(f"Instrução: '{instrucao_fora_escopo}'\n")

    with patch("httpx.Client.get", side_effect=mock_get_logistica):
        resp = client.post("/agent/executar", json={"instrucao": instrucao_fora_escopo})
        import json
        print("Resposta JSON:")
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
        assert resp.status_code == 200
        assert resp.json()["sucesso"] is False
        print("✅ Subcenário 3.3 (Fora de Escopo) APROVADO!")


if __name__ == "__main__":
    try:
        testar_cenario_1()
        testar_cenario_2()
        testar_cenario_3()
        print("\n" + "=" * 80)
        print(" 🎉 TODOS OS CENÁRIOS DE TESTE OBRIGATÓRIOS DO EDITAL PASSARAM COM SUCESSO! ")
        print("=" * 80 + "\n")
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
