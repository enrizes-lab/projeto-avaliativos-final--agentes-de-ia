import os
import json
from typing import Any, Dict, List, Literal
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode

from agent.state import EstadoAgente
from agent.prompts import SYSTEM_PROMPT
from agent.tools import FERRAMENTAS_AGENTE

load_dotenv()

# Limite máximo de iterações do grafo para evitar loops infinitos
MAX_ITERACOES = 8


def obter_llm():
    """Instancia o modelo Groq configurado por variáveis de ambiente."""
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        # Permite carregar mesmo sem chave em testes de importação
        pass

    modelo = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    max_tokens = int(os.getenv("GROQ_MAX_TOKENS", "600"))
    return ChatGroq(
        api_key=groq_api_key,
        model=modelo,
        temperature=0.0,
        max_tokens=max_tokens
    )


# 1. NÓ DO AGENTE (RACIOCÍNIO E LLM)
def no_agente(state: EstadoAgente) -> Dict[str, Any]:
    """
    Invoca o modelo de linguagem com o prompt de sistema e o histórico de mensagens.
    Incrementa o contador de iterações do estado compartilhado.
    """
    llm = obter_llm()
    llm_com_tools = llm.bind_tools(FERRAMENTAS_AGENTE)

    # Garante que o SystemMessage seja a primeira mensagem enviada
    mensagens = [SYSTEM_PROMPT] + list(state["messages"])
    resposta = llm_com_tools.invoke(mensagens)

    return {
        "messages": [resposta],
        "iteracoes": state.get("iteracoes", 0) + 1
    }


# 2. NÓ DE EXECUÇÃO DE FERRAMENTAS E CAPTURA DE ESTADO OPERACIONAL
# Instância do ToolNode do LangGraph
executador_ferramentas = ToolNode(FERRAMENTAS_AGENTE)


def no_ferramentas(state: EstadoAgente) -> Dict[str, Any]:
    """
    Executa as chamadas de ferramentas geradas pelo LLM e atualiza
    os campos operacionais do EstadoAgente com os dados retornados.
    """
    resultado_tools = executador_ferramentas.invoke(state)
    novas_mensagens = resultado_tools.get("messages", [])

    atualizacoes_estado: Dict[str, Any] = {"messages": novas_mensagens}

    # Analisa as respostas das ferramentas para popular o estado tipado
    for msg in novas_mensagens:
        if isinstance(msg, ToolMessage):
            try:
                conteudo = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                if isinstance(conteudo, dict):
                    # Captura de dados da empresa
                    if "empresa_id" in conteudo:
                        atualizacoes_estado["empresa_id"] = conteudo["empresa_id"]
                    if "nome_fantasia" in conteudo:
                        atualizacoes_estado["nome_empresa"] = conteudo["nome_fantasia"]

                    # Captura de dados da assinatura
                    if "assinatura_id" in conteudo:
                        atualizacoes_estado["assinatura_id"] = conteudo["assinatura_id"]
                    if "plano" in conteudo:
                        atualizacoes_estado["plano_assinatura"] = conteudo["plano"]
                    if "status" in conteudo:
                        atualizacoes_estado["status_assinatura"] = conteudo["status"]
                    if "saldo_creditos_api" in conteudo:
                        atualizacoes_estado["saldo_atual"] = conteudo["saldo_creditos_api"]

                    # Captura de dados de inclusão de créditos
                    if "novo_saldo" in conteudo:
                        atualizacoes_estado["novo_saldo"] = conteudo["novo_saldo"]
                        atualizacoes_estado["status_operacao"] = "SUCESSO"
                    if "creditos_adicionados" in conteudo:
                        atualizacoes_estado["creditos_solicitados"] = conteudo["creditos_adicionados"]

                    # Captura de erros ou recusas fundamentadas
                    if conteudo.get("sucesso") is False:
                        if conteudo.get("erro") in ("TETO_OPERACIONAL_EXCEDIDO", "ASSINATURA_INATIVA"):
                            atualizacoes_estado["status_operacao"] = "RECUSADO"
                            atualizacoes_estado["motivo_recusa"] = conteudo.get("mensagem")
                        elif conteudo.get("erro") in ("EMPRESA_NAO_ENCONTRADA", "AMBIGUIDADE_EMPRESAS"):
                            atualizacoes_estado["status_operacao"] = "RECUSADO"
                            atualizacoes_estado["motivo_recusa"] = conteudo.get("mensagem")
            except Exception:
                pass

    return atualizacoes_estado


# 3. NÓ DE CONSOLIDAÇÃO E FINALIZAÇÃO
def no_finalizar(state: EstadoAgente) -> Dict[str, Any]:
    """
    Consolida o parecer final e define o status da operação caso ainda esteja pendente.
    """
    ultima_mensagem = state["messages"][-1]
    texto_resposta = ultima_mensagem.content if isinstance(ultima_mensagem, AIMessage) else str(ultima_mensagem)

    status_atual = state.get("status_operacao", "PENDENTE")

    if status_atual == "PENDENTE":
        texto_lower = str(texto_resposta).lower()
        if any(termo in texto_lower for termo in ["recusad", "bloquead", "excede", "inativ", "não encontrad", "ambígu"]):
            status_atual = "RECUSADO"
        elif "sucesso" in texto_lower or "adicionad" in texto_lower:
            status_atual = "SUCESSO"
        else:
            status_atual = "CONCLUIDO"

    return {
        "status_operacao": status_atual,
        "parecer_final": texto_resposta
    }


# 4. CONDITIONAL EDGES (TRANSIÇÕES CONDICIONAIS)
def decidir_proximo_passo(state: EstadoAgente) -> Literal["ferramentas", "finalizar"]:
    """
    Avalia a resposta do nó agente para decidir se executa ferramentas,
    se interrompe por limite de iterações ou se encaminha para finalização.
    """
    # Proteção contra loops infinitos (Requisito 60 do Edital)
    if state.get("iteracoes", 0) >= MAX_ITERACOES:
        return "finalizar"

    ultima_mensagem = state["messages"][-1]
    if isinstance(ultima_mensagem, AIMessage) and ultima_mensagem.tool_calls:
        return "ferramentas"

    return "finalizar"


# 5. CONSTRUÇÃO E COMPILAÇÃO DO GRAFO (StateGraph)
def criar_grafo():
    """Constrói e compila o fluxo StateGraph do agente com LangGraph."""
    workflow = StateGraph(EstadoAgente)

    # Adição dos nós com responsabilidades definidas
    workflow.add_node("agente", no_agente)
    workflow.add_node("ferramentas", no_ferramentas)
    workflow.add_node("finalizar", no_finalizar)

    # Fluxo e transições
    workflow.add_edge(START, "agente")
    workflow.add_conditional_edges("agente", decidir_proximo_passo)
    workflow.add_edge("ferramentas", "agente")  # Loop de volta ao agente após executar ferramentas
    workflow.add_edge("finalizar", END)

    return workflow.compile()


# Grafo compilado pronto para uso
grafo_agente = criar_grafo()
