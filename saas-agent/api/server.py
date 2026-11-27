import os
from typing import Any, Dict, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage

from agent.state import EstadoAgente
from agent.graph import grafo_agente

load_dotenv()

# =====================================================================
# 1. INICIALIZAÇÃO DA APLICAÇÃO FASTAPI
# =====================================================================

app = FastAPI(
    title="Customer Success AI Agent API",
    description=(
        "API REST para orquestração do Agente de IA de Customer Success (SaaS B2B). "
        "Capaz de interpretar solicitações em linguagem natural, consultar empresas e "
        "assinaturas no SaaS base, validar regras de negócio e realizar inclusão de créditos de API com segurança."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configuração de CORS para permitir integração com dashboards e frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================================
# 2. SCHEMAS DE ENTRADA E SAÍDA DA API
# =====================================================================

class ExecutarAgenteRequest(BaseModel):
    """Payload de entrada contendo o comando em linguagem natural do analista de CS."""
    instrucao: str = Field(
        ...,
        min_length=3,
        examples=["Consulte a assinatura da empresa Logística Sul e adicione 1.500 créditos extras de API."],
        description="Instrução operacional enviada pelo analista de Customer Success."
    )


class DadosConsultados(BaseModel):
    """Dados cadastrais e financeiros consultados e operados no SaaS base."""
    empresa_id: Optional[int] = None
    nome_empresa: Optional[str] = None
    assinatura_id: Optional[int] = None
    plano: Optional[str] = None
    status_assinatura: Optional[str] = None
    saldo_anterior: Optional[int] = None
    creditos_adicionados: Optional[int] = None
    novo_saldo: Optional[int] = None


class ExecutarAgenteResponse(BaseModel):
    """Resposta estruturada consolidada contendo parecer e auditoria da execução."""
    sucesso: bool = Field(
        ...,
        description="Indica se a operação foi executada com êxito ou se foi recusada/falhou."
    )
    status_operacao: str = Field(
        ...,
        description="Status consolidado: SUCESSO, RECUSADO, CONCLUIDO ou ERRO."
    )
    parecer: str = Field(
        ...,
        description="Parecer textual completo e fundamentado gerado pelo Agente de IA."
    )
    dados_consultados: DadosConsultados = Field(
        ...,
        description="Estrutura de dados com todos os identificadores e valores transacionados."
    )
    total_iteracoes: int = Field(
        ...,
        description="Número de passos/iterações executados pelo grafo LangGraph."
    )


# =====================================================================
# 3. ENDPOINTS DA API
# =====================================================================

@app.get("/health", tags=["Status"])
def health_check():
    """Endpoint de checagem de saúde da API do agente."""
    return {
        "status": "online",
        "servico": "Customer Success AI Agent API",
        "versao": "1.0.0"
    }


@app.post(
    "/agent/executar",
    response_model=ExecutarAgenteResponse,
    status_code=status.HTTP_200_OK,
    tags=["Agente Operacional"]
)
def executar_agente(payload: ExecutarAgenteRequest) -> ExecutarAgenteResponse:
    """
    Recebe a solicitação em linguagem natural, aciona o fluxo no LangGraph e
    retorna a resposta estruturada em JSON com o parecer e os dados operacionais.
    """
    try:
        # Prepara o estado inicial tipado
        estado_inicial: EstadoAgente = {
            "messages": [HumanMessage(content=payload.instrucao.strip())],
            "instrucao_original": payload.instrucao.strip(),
            "empresa_id": None,
            "nome_empresa": None,
            "assinatura_id": None,
            "plano_assinatura": None,
            "status_assinatura": None,
            "saldo_atual": None,
            "creditos_solicitados": None,
            "novo_saldo": None,
            "status_operacao": "PENDENTE",
            "motivo_recusa": None,
            "parecer_final": None,
            "iteracoes": 0
        }

        # Invoca o grafo LangGraph compilado com limite seguro de recursão
        estado_final = grafo_agente.invoke(
            estado_inicial,
            config={"recursion_limit": 15}
        )

        status_op = estado_final.get("status_operacao", "CONCLUIDO")
        sucesso_booleano = (status_op == "SUCESSO")

        # Constrói o objeto estruturado de dados consultados
        dados = DadosConsultados(
            empresa_id=estado_final.get("empresa_id"),
            nome_empresa=estado_final.get("nome_empresa"),
            assinatura_id=estado_final.get("assinatura_id"),
            plano=estado_final.get("plano_assinatura"),
            status_assinatura=estado_final.get("status_assinatura"),
            saldo_anterior=estado_final.get("saldo_atual"),
            creditos_adicionados=estado_final.get("creditos_solicitados"),
            novo_saldo=estado_final.get("novo_saldo")
        )

        return ExecutarAgenteResponse(
            sucesso=sucesso_booleano,
            status_operacao=status_op,
            parecer=estado_final.get("parecer_final") or "Operação processada pelo agente.",
            dados_consultados=dados,
            total_iteracoes=estado_final.get("iteracoes", 1)
        )

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno durante a execução do agente: {str(exc)}"
        )


@app.post(
    "/agent/chat",
    response_model=ExecutarAgenteResponse,
    tags=["Agente Operacional"],
    include_in_schema=False
)
def chat_agente_alias(payload: ExecutarAgenteRequest) -> ExecutarAgenteResponse:
    """Alias compatível para /agent/chat."""
    return executar_agente(payload)


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("AGENT_HOST", "0.0.0.0")
    port = int(os.getenv("AGENT_PORT", "8001"))
    uvicorn.run("api.server:app", host=host, port=port, reload=True)
