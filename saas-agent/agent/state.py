from typing import Annotated, Any, Dict, List, Optional
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class EstadoAgente(TypedDict):
    """
    Estado tipado compartilhado entre todas as etapas e nós do LangGraph.
    Separa de forma clara o histórico de mensagens conversacionais dos
    dados operacionais da solicitação de Customer Success.
    """
    # Histórico sequencial de mensagens (System, Human, AI, Tool)
    messages: Annotated[List[BaseMessage], add_messages]

    # Instrução original recebida em linguagem natural
    instrucao_original: str

    # Dados cadastrais identificados da empresa
    empresa_id: Optional[int]
    nome_empresa: Optional[str]

    # Dados da assinatura no SaaS
    assinatura_id: Optional[int]
    plano_assinatura: Optional[str]
    status_assinatura: Optional[str]
    saldo_atual: Optional[int]

    # Dados da operação de créditos
    creditos_solicitados: Optional[int]
    novo_saldo: Optional[int]

    # Status e parecer consolidado da operação
    # Valores possíveis: "PENDENTE", "SUCESSO", "RECUSADO", "ERRO"
    status_operacao: str
    motivo_recusa: Optional[str]
    parecer_final: Optional[str]

    # Controle de iterações para evitar loops infinitos
    iteracoes: int
