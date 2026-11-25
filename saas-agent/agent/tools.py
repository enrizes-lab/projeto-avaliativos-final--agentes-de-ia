import os
from typing import Any, Dict, List, Optional
import httpx
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import tool

# URL base da API SaaS (configurável via variável de ambiente)
SAAS_API_URL = os.getenv("SAAS_API_URL", "http://localhost:8000").rstrip("/")

# Limite operacional máximo de créditos permitido por operação
LIMITE_MAXIMO_CREDITOS = 3000


# =====================================================================
# 1. SCHEMAS PYDANTIC PARA VALIDAÇÃO DE ENTRADA E SAÍDA
# =====================================================================

class BuscarEmpresaInput(BaseModel):
    """Schema para busca de empresas cadastradas no SaaS."""
    nome: str = Field(
        ...,
        min_length=1,
        description="Nome ou termo parcial do nome fantasia da empresa a ser consultada."
    )


class ConsultarAssinaturaInput(BaseModel):
    """Schema para consulta de assinatura de uma empresa."""
    empresa_id: int = Field(
        ...,
        gt=0,
        description="Identificador numérico único da empresa no sistema SaaS."
    )


class IncluirCreditosInput(BaseModel):
    """Schema para inclusão de créditos de API com validação estrita de negócio."""
    assinatura_id: int = Field(
        ...,
        gt=0,
        description="Identificador numérico único da assinatura do cliente."
    )
    quantidade: int = Field(
        ...,
        description=f"Quantidade inteira de créditos a serem adicionados (deve ser entre 1 e {LIMITE_MAXIMO_CREDITOS})."
    )
    motivo: str = Field(
        default="Bonificação solicitada via Customer Success",
        min_length=3,
        description="Justificativa clara da inclusão dos créditos para fins de auditoria interna."
    )

    @field_validator("quantidade")
    @classmethod
    def validar_limite_creditos(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("A quantidade de créditos deve ser estritamente positiva (maior que zero).")
        if v > LIMITE_MAXIMO_CREDITOS:
            raise ValueError(
                f"Operação recusada: a quantidade de {v} créditos ultrapassa o teto operacional máximo "
                f"permitido de {LIMITE_MAXIMO_CREDITOS} créditos por solicitação."
            )
        return v


# =====================================================================
# 2. FERRAMENTAS LANGCHAIN (@tool) COM INTEGRAÇÃO HTTP
# =====================================================================

@tool("buscar_empresa", args_schema=BuscarEmpresaInput)
def buscar_empresa(nome: str) -> Dict[str, Any]:
    """
    Busca empresas no SaaS pelo nome fantasia.
    Retorna os dados cadastrais da empresa se encontrada, alerta em caso de empresa inexistente,
    ou lista as alternativas caso haja ambiguidade (mais de uma empresa com nome similar).
    """
    try:
        url = f"{SAAS_API_URL}/empresas"
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params={"nome": nome.strip()})

        if response.status_code == 200:
            empresas: List[Dict[str, Any]] = response.json()

            if not empresas:
                return {
                    "sucesso": False,
                    "erro": "EMPRESA_NAO_ENCONTRADA",
                    "mensagem": f"Nenhuma empresa encontrada com o nome '{nome}'. Verifique o nome digitado.",
                    "total_encontrado": 0,
                    "empresas": []
                }

            if len(empresas) > 1:
                return {
                    "sucesso": False,
                    "erro": "AMBIGUIDADE_EMPRESAS",
                    "mensagem": f"Foram encontradas {len(empresas)} empresas similares para '{nome}'. Solicite ao analista que especifique o nome exato.",
                    "total_encontrado": len(empresas),
                    "empresas": [
                        {
                            "id": e["id"],
                            "nome_fantasia": e["nome_fantasia"],
                            "cnpj": e["cnpj"],
                            "dominio": e["dominio_corporativo"]
                        }
                        for e in empresas
                    ]
                }

            empresa = empresas[0]
            return {
                "sucesso": True,
                "empresa_id": empresa["id"],
                "nome_fantasia": empresa["nome_fantasia"],
                "cnpj": empresa["cnpj"],
                "dominio": empresa["dominio_corporativo"]
            }

        return {
            "sucesso": False,
            "erro": f"HTTP_{response.status_code}",
            "mensagem": f"Falha na API SaaS ao buscar empresa: {response.text}"
        }

    except httpx.RequestError as exc:
        return {
            "sucesso": False,
            "erro": "FALHA_CONEXAO_SAAS",
            "mensagem": f"Erro de comunicação com a API SaaS: {str(exc)}"
        }


@tool("consultar_assinatura", args_schema=ConsultarAssinaturaInput)
def consultar_assinatura(empresa_id: int) -> Dict[str, Any]:
    """
    Consulta a assinatura vigente e o saldo atual de créditos de API de uma empresa pelo seu empresa_id.
    Retorna o status da assinatura (ATIVA ou INATIVA), plano, saldo atual de créditos e identificador da assinatura.
    """
    try:
        url = f"{SAAS_API_URL}/assinaturas/{empresa_id}"
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url)

        if response.status_code == 200:
            assinaturas: List[Dict[str, Any]] = response.json()
            if not assinaturas:
                return {
                    "sucesso": False,
                    "erro": "ASSINATURA_NAO_ENCONTRADA",
                    "mensagem": f"Nenhuma assinatura vinculada à empresa com ID {empresa_id}."
                }

            # Seleciona a primeira assinatura da empresa
            assinatura = assinaturas[0]
            return {
                "sucesso": True,
                "assinatura_id": assinatura["id"],
                "empresa_id": assinatura["empresa_id"],
                "plano": assinatura["plano"],
                "status": assinatura["status"].upper(),
                "saldo_creditos_api": assinatura["saldo_creditos_api"],
                "limite_usuarios": assinatura.get("limite_usuarios", 0)
            }

        if response.status_code == 404:
            return {
                "sucesso": False,
                "erro": "ASSINATURA_NAO_ENCONTRADA",
                "mensagem": f"Empresa ID {empresa_id} não possui assinatura cadastrada no sistema."
            }

        return {
            "sucesso": False,
            "erro": f"HTTP_{response.status_code}",
            "mensagem": f"Falha ao consultar assinatura: {response.text}"
        }

    except httpx.RequestError as exc:
        return {
            "sucesso": False,
            "erro": "FALHA_CONEXAO_SAAS",
            "mensagem": f"Erro de comunicação com a API SaaS: {str(exc)}"
        }


@tool("incluir_creditos", args_schema=IncluirCreditosInput)
def incluir_creditos(assinatura_id: int, quantidade: int, motivo: str = "Bonificação CS") -> Dict[str, Any]:
    """
    Inclui créditos de API em uma assinatura ativa do SaaS.
    Valida previamente o limite operacional (máximo 3.000 créditos) e registra na auditoria interna.
    Retorna o novo saldo consolidado da assinatura.
    """
    # 1. Validação estrita das regras de negócio
    if quantidade <= 0:
        return {
            "sucesso": False,
            "erro": "QUANTIDADE_INVALIDA",
            "mensagem": "A quantidade de créditos solicitada deve ser um valor positivo maior que zero."
        }

    if quantidade > LIMITE_MAXIMO_CREDITOS:
        return {
            "sucesso": False,
            "erro": "TETO_OPERACIONAL_EXCEDIDO",
            "mensagem": (
                f"Bloqueio de Regra de Negócio: A solicitação de {quantidade} créditos excede o teto "
                f"máximo permitido de {LIMITE_MAXIMO_CREDITOS} créditos extras por operação."
            )
        }

    # 2. Requisição para o backend SaaS
    try:
        url = f"{SAAS_API_URL}/assinaturas/{assinatura_id}/creditos"
        payload = {
            "quantidade": quantidade,
            "motivo": motivo
        }

        with httpx.Client(timeout=10.0) as client:
            response = client.post(url, json=payload)

        if response.status_code == 201:
            assinatura_atualizada = response.json()
            return {
                "sucesso": True,
                "assinatura_id": assinatura_atualizada["id"],
                "status": assinatura_atualizada["status"],
                "saldo_anterior": assinatura_atualizada["saldo_creditos_api"] - quantidade,
                "creditos_adicionados": quantidade,
                "novo_saldo": assinatura_atualizada["saldo_creditos_api"],
                "mensagem": f"Sucesso: {quantidade} créditos adicionados com êxito à assinatura {assinatura_id}."
            }

        if response.status_code == 422:
            detalhe = response.json().get("detail", response.text)
            return {
                "sucesso": False,
                "erro": "ASSINATURA_INATIVA",
                "mensagem": f"Operação recusada pelo SaaS: {detalhe}"
            }

        if response.status_code == 404:
            return {
                "sucesso": False,
                "erro": "ASSINATURA_NAO_ENCONTRADA",
                "mensagem": f"Assinatura ID {assinatura_id} não encontrada no SaaS."
            }

        return {
            "sucesso": False,
            "erro": f"HTTP_{response.status_code}",
            "mensagem": f"Erro ao adicionar créditos: {response.text}"
        }

    except httpx.RequestError as exc:
        return {
            "sucesso": False,
            "erro": "FALHA_CONEXAO_SAAS",
            "mensagem": f"Erro de comunicação com a API SaaS: {str(exc)}"
        }


# Lista de ferramentas disponibilizadas para o modelo LLM
FERRAMENTAS_AGENTE = [buscar_empresa, consultar_assinatura, incluir_creditos]
