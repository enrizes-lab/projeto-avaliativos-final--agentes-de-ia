import os
import sys
from typing import Any, Dict, Optional

# Garante que a raiz do saas-agent esteja no sys.path para importação de agent.*
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse, Response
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
# 3. ENDPOINTS DA API E INTERFACE WEB
# =====================================================================

@app.get("/", response_class=HTMLResponse, tags=["Interface Web"])
def painel_web():
    """Interface visual interativa no navegador para testes diretos do agente."""
    return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CS SaaS Agent - Painel Operacional</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>body { font-family: 'Inter', sans-serif; }</style>
</head>
<body class="bg-slate-900 text-slate-100 min-h-screen flex flex-col">
    <header class="border-b border-slate-800 bg-slate-950/80 backdrop-blur sticky top-0 z-50">
        <div class="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
            <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center font-bold text-lg shadow-lg shadow-blue-500/20">🤖</div>
                <div>
                    <h1 class="text-lg font-bold text-white flex items-center gap-2">
                        CS SaaS Agent <span class="text-xs font-semibold px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">LangGraph</span>
                    </h1>
                    <p class="text-xs text-slate-400">Painel Operacional de Customer Success • Projeto Avaliativo</p>
                </div>
            </div>
            <div class="flex items-center gap-3">
                <a href="/docs" target="_blank" class="text-xs font-semibold px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition flex items-center gap-1.5">
                    <span>Swagger (/docs)</span> ↗
                </a>
            </div>
        </div>
    </header>

    <main class="max-w-5xl mx-auto px-4 py-6 flex-1 flex flex-col w-full gap-4">
        <!-- Botões de Teste Rápido dos Cenários do Edital -->
        <div class="bg-slate-950/50 border border-slate-800/80 rounded-2xl p-4">
            <p class="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">⚡ Testes Rápidos dos Cenários do Edital:</p>
            <div class="flex flex-wrap gap-2">
                <button onclick="preencher('Consulte a assinatura da empresa Logística Sul e adicione 1.500 créditos extras de API.')" class="text-xs bg-slate-800 hover:bg-blue-600 hover:text-white text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition">
                    🧪 Cenário 1: Logística Sul (+1.500)
                </button>
                <button onclick="preencher('Consulte o status e adicione 1000 créditos para a empresa Alpha.')" class="text-xs bg-slate-800 hover:bg-amber-600 hover:text-white text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition">
                    🧪 Cenário 2.1: Ambiguidade ('Alpha')
                </button>
                <button onclick="preencher('Adicione 500 créditos para a empresa Padaria Estrela do Norte.')" class="text-xs bg-slate-800 hover:bg-red-600 hover:text-white text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition">
                    🧪 Cenário 2.2: Empresa Inexistente
                </button>
                <button onclick="preencher('Por favor, bonifique a empresa Logística Sul com 5.000 créditos extras.')" class="text-xs bg-slate-800 hover:bg-purple-600 hover:text-white text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition">
                    🧪 Cenário 3.1: Exceder Teto (5.000)
                </button>
                <button onclick="preencher('Adicione 500 créditos para a TechFlow Soluções.')" class="text-xs bg-slate-800 hover:bg-rose-600 hover:text-white text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition">
                    🧪 Cenário 3.2: Assinatura Inativa
                </button>
                <button onclick="preencher('Faça o upgrade da assinatura da empresa Logística Sul para o plano ENTERPRISE.')" class="text-xs bg-slate-800 hover:bg-orange-600 hover:text-white text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition">
                    🧪 Cenário 3.3: Fora de Escopo
                </button>
            </div>
        </div>

        <!-- Área de Conversa / Resultados -->
        <div id="chat-container" class="flex-1 bg-slate-950/60 border border-slate-800/80 rounded-2xl p-5 overflow-y-auto space-y-4 min-h-[360px]">
            <div class="flex gap-3 text-sm">
                <div class="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center shrink-0 text-sm">🤖</div>
                <div class="bg-slate-900 border border-slate-800 rounded-2xl px-4 py-3 max-w-2xl text-slate-300">
                    <p class="font-medium text-white mb-1">Olá, Analista de CS!</p>
                    <p class="text-xs text-slate-400">Estou pronto para processar solicitações operacionais. Você pode digitar sua instrução abaixo em linguagem natural ou clicar em um dos testes rápidos acima.</p>
                </div>
            </div>
        </div>

        <!-- Barra de Entrada de Comando -->
        <form id="chat-form" onsubmit="enviarInstrucao(event)" class="flex gap-2">
            <input type="text" id="input-instrucao" placeholder="Ex.: Consulte a assinatura da empresa Logística Sul e adicione 1.500 créditos..." class="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-blue-500 transition placeholder-slate-500" required>
            <button type="submit" id="btn-enviar" class="bg-blue-600 hover:bg-blue-500 text-white font-medium px-6 py-3 rounded-xl text-sm transition flex items-center gap-2 shadow-lg shadow-blue-500/20 disabled:opacity-50">
                <span>Executar</span>
            </button>
        </form>
    </main>

    <footer class="border-t border-slate-800/80 py-3 text-center text-xs text-slate-500">
        Desenvolvido por Henrique Goulart • Orquestrado com LangGraph & FastAPI
    </footer>

    <script>
        function preencher(texto) {
            document.getElementById('input-instrucao').value = texto;
            document.getElementById('input-instrucao').focus();
        }

        async function enviarInstrucao(e) {
            e.preventDefault();
            const input = document.getElementById('input-instrucao');
            const btn = document.getElementById('btn-enviar');
            const container = document.getElementById('chat-container');
            const instrucao = input.value.trim();
            if (!instrucao) return;

            // Renderiza mensagem do usuário
            container.innerHTML += `
                <div class="flex gap-3 text-sm justify-end">
                    <div class="bg-blue-600 text-white rounded-2xl px-4 py-3 max-w-2xl">
                        <p>${instrucao}</p>
                    </div>
                </div>
            `;
            input.value = '';
            input.disabled = true;
            btn.disabled = true;
            btn.innerHTML = '<span>Processando...</span>';
            container.scrollTop = container.scrollHeight;

            try {
                const res = await fetch('/agent/executar', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({instrucao: instrucao})
                });
                const data = await res.json();

                const isSuccess = data.sucesso;
                const statusBadge = isSuccess 
                    ? '<span class="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-semibold text-xs">SUCESSO</span>'
                    : '<span class="px-2 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/20 font-semibold text-xs">RECUSADO / BLOQUEADO</span>';

                let tabelaHtml = '';
                if (data.dados_consultados && (data.dados_consultados.empresa_id || data.dados_consultados.assinatura_id)) {
                    const d = data.dados_consultados;
                    tabelaHtml = `
                        <div class="mt-3 p-3 bg-slate-950/70 border border-slate-800/80 rounded-xl text-xs space-y-1">
                            <p class="font-semibold text-slate-300 mb-1">📊 Dados Operacionais Capturados:</p>
                            <div class="grid grid-cols-2 gap-2 text-slate-400">
                                <div><span class="text-slate-500">Empresa:</span> ${d.nome_empresa || 'N/A'} (ID: ${d.empresa_id || 'N/A'})</div>
                                <div><span class="text-slate-500">Assinatura ID:</span> ${d.assinatura_id || 'N/A'} (${d.plano || 'N/A'})</div>
                                <div><span class="text-slate-500">Status Assinatura:</span> ${d.status_assinatura || 'N/A'}</div>
                                <div><span class="text-slate-500">Saldo Anterior:</span> ${d.saldo_anterior ?? 'N/A'}</div>
                                <div><span class="text-slate-500">Créditos Adicionados:</span> ${d.creditos_adicionados ? '+ ' + d.creditos_adicionados : '0'}</div>
                                <div><span class="text-slate-500 font-semibold">Novo Saldo:</span> <span class="text-white font-bold">${d.novo_saldo ?? 'N/A'}</span></div>
                            </div>
                        </div>
                    `;
                }

                container.innerHTML += `
                    <div class="flex gap-3 text-sm">
                        <div class="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center shrink-0 text-sm">🤖</div>
                        <div class="bg-slate-900 border border-slate-800 rounded-2xl px-4 py-3 max-w-2xl text-slate-200">
                            <div class="flex items-center justify-between mb-2">
                                <span class="text-xs text-slate-400 font-medium">Parecer do Agente • ${data.total_iteracoes} iterações</span>
                                ${statusBadge}
                            </div>
                            <div class="whitespace-pre-wrap leading-relaxed text-xs md:text-sm text-slate-300">${data.parecer}</div>
                            ${tabelaHtml}
                        </div>
                    </div>
                `;
            } catch (err) {
                container.innerHTML += `
                    <div class="flex gap-3 text-sm">
                        <div class="w-8 h-8 rounded-lg bg-red-600 flex items-center justify-center shrink-0 text-sm">⚠️</div>
                        <div class="bg-red-950/40 border border-red-800/80 rounded-2xl px-4 py-3 max-w-2xl text-red-200">
                            <p class="font-semibold text-xs mb-1">Erro na requisição:</p>
                            <p class="text-xs">${err.message}</p>
                        </div>
                    </div>
                `;
            } finally {
                input.disabled = false;
                btn.disabled = false;
                btn.innerHTML = '<span>Executar</span>';
                input.focus();
                container.scrollTop = container.scrollHeight;
            }
        }
    </script>
</body>
</html>
"""



@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Retorna resposta vazia para requisição automática de ícone do navegador."""
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
