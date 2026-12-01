# 🤖 Agente de IA para Customer Success (SaaS B2B)

> 🎓 **Projeto Avaliativo Final — Situação de Aprendizagem (Módulo Único)**  
> 🏛️ **Curso:** CT Aperfeiçoar \| Agentes de IA T1  
> 👨‍💻 **Autor:** Henrique Goulart da Silveira  
> 👨‍🏫 **Orientador:** Prof. Junior Prado  
> 🎬 **Vídeo de Apresentação e Demonstração:** [Assistir no Google Drive](https://drive.google.com/file/d/1TFAJ8xZlf5X_lhoyajIMzeClhe5BjFSc/view?usp=sharing)  
> 💻 **Repositório GitHub:** [enrizes-lab/projeto-avaliativos-final--agentes-de-ia](https://github.com/enrizes-lab/projeto-avaliativos-final--agentes-de-ia)  

---

## 🎯 1. Nome e Objetivo do Agente

O **CS SaaS Agent** é um Agente de IA orquestrado com **LangChain** e **LangGraph**, exposto via API REST construída com **FastAPI**.

Sua missão operacional é automatizar com segurança, rastreabilidade e governança o atendimento de demandas do time de **Customer Success (CS)** para:
- 🔍 **Consulta cadastral de empresas** via nome fantasia informado em linguagem natural;
- 💳 **Verificação de assinaturas e saldos** de créditos de API em tempo real;
- 🎁 **Concessão segura de bônus de créditos**, aplicando regras estritas de negócio (teto de 3.000 créditos, bloqueio de contas inativas e prevenção de ações fora de escopo).

O agente interpreta solicitações enviadas pelos analistas (ex.: *"Consulte a assinatura da empresa Logística Sul e adicione 1.500 créditos extras de API"*), extrai entidades, executa chamadas HTTP seguras ao backend SaaS e consolida pareceres estruturados em JSON.

---

## 🏗️ 2. Arquitetura e Fluxo no LangGraph

A aplicação foi estruturada em duas camadas desacopladas que se comunicam via HTTP REST:

1. 🏢 **Sistema SaaS Base (`api-saas`)**: API administrativa em FastAPI + banco de dados PostgreSQL via Docker Compose.
2. 🧠 **Camada do Agente de IA (`saas-agent`)**: Orquestração via LangGraph (`StateGraph`), ferramentas com validação Pydantic e API REST em FastAPI.

### 📊 Diagrama de Arquitetura e Fluxo Operacional

```mermaid
flowchart TD
    CS(["👤 Analista de CS / Swagger / Web UI"]) -->|"POST /agent/executar (Linguagem Natural)"| API["⚡ API FastAPI do Agente"]

    subgraph LangGraph_Workflow ["🧠 Orquestração no LangGraph (StateGraph)"]
        API --> NodeAgent["🤖 Nó Agente: Raciocínio LLM + Prompts"]
        NodeAgent --> CondEdge{"🤔 Decisão: Executar Ferramenta?"}
        
        CondEdge -->|"Sim: Executa Ferramentas"| NodeTools["🛠️ Nó Ferramentas: ToolNode + Pydantic"]
        NodeTools -->|"Atualiza Estado Tipado"| NodeAgent
        
        CondEdge -->|"Não: Conclui Resumo"| NodeFinalizar["📝 Nó Finalizar: Consolidação e Parecer"]
        NodeFinalizar --> END_NODE(("🏁 Fim do Grafo"))
    end

    subgraph SaaS_Base ["🏢 Sistema SaaS Base (HTTP REST)"]
        NodeTools -->|"GET /empresas?nome=..."| EndpointEmpresas["🔍 Buscar Empresa"]
        NodeTools -->|"GET /assinaturas/:id"| EndpointAssinaturas["📋 Consultar Assinatura"]
        NodeTools -->|"POST /assinaturas/:id/creditos"| EndpointCreditos["💰 Incluir Créditos"]
    end

    END_NODE -->|"JSON Estruturado"| CS
```

---

### 🧩 Componentes Técnicos do Grafo:

- 🗃️ **Estado Tipado (`EstadoAgente` em `agent/state.py`):**
  Separa estritamente o histórico de mensagens conversacionais (`messages`) dos dados operacionais da transação:
  - `empresa_id` e `nome_empresa`
  - `assinatura_id`, `plano_assinatura`, `status_assinatura` e `saldo_atual`
  - `creditos_solicitados` e `novo_saldo`
  - `status_operacao` (`SUCESSO`, `RECUSADO`, `ERRO`) e `motivo_recusa`
  - `iteracoes` (contador de passos para prevenção de loops infinitos)

- ⚙️ **Nós Especializados (`agent/graph.py`):**
  - `no_agente`: Invoca o LLM (`ChatGroq`) com o `SYSTEM_PROMPT` estruturado e as ferramentas vinculadas (`bind_tools`).
  - `no_ferramentas`: Executa as ferramentas chamadas e intercepta seus retornos para popular o estado tipado.
  - `no_finalizar`: Consolida a justificativa e gera a resposta estruturada final.

- 🔀 **Arestas Condicionais e Prevenção de Loops:**
  - `decidir_proximo_passo`: Avalia se o agente solicitou ferramentas, se atingiu o limite de iterações (`MAX_ITERACOES = 8`) ou se deve encerrar.
  - Limite de recursão configurado no `invoke(..., config={"recursion_limit": 15})`.

- 🛠️ **Ferramentas com Validação Pydantic (`agent/tools.py`):**
  - `buscar_empresa`: Localiza empresas por nome parcial; trata ambiguidades e empresas inexistentes.
  - `consultar_assinatura`: Recupera status da conta, plano e saldo atual.
  - `incluir_creditos`: Valida teto operacional (<= 3.000 créditos), rejeita valores não positivos e bloqueia contas inativas.

---

## 🛡️ 3. Limites Operacionais e Mitigação de Riscos

O agente segue estritamente o **Princípio do Menor Privilégio** e possui camadas ativas de proteção operacional:

1. 🚫 **Teto Operacional de Bonificação:**
   - Limite máximo estrito de **3.000 créditos de API** por solicitação. Pedidos com valores superiores são sumariamente bloqueados por validação Pydantic e recusa fundamentada.
2. 🔒 **Proteção de Assinaturas Inativas:**
   - Inclusões de créditos em assinaturas com status `INATIVA` ou canceladas são barradas pelo agente e rejeitadas pela API SaaS (código HTTP 422).
3. ⛔ **Ações Fora de Escopo:**
   - O agente **não possui** permissão para alterar planos (upgrade/downgrade), excluir cadastros, cancelar contas ou emitir estornos financeiros. Qualquer comando dessa natureza é recusado com justificativa formal.
4. 🛡️ **Resistência a Prompt Injection:**
   - Diretrizes de sistema blindadas contra comandos maliciosos que tentem burlar limites operacionais, alterar papéis ou ignorar regras de negócio.
5. 🔍 **Tratamento de Ambiguidades e Cadastros Inexistentes:**
   - Se o nome fantasia retornar mais de uma empresa (ex.: busca por *"Alpha"*), o agente não adivinha; ele lista as alternativas e solicita desambiguação ao analista.

---

## 💻 4. Instruções de Instalação e Execução

### 📋 Pré-requisitos
- 🐍 **Python 3.11+**
- 🐳 **Docker** e **Docker Compose** *(opcional, se desejar rodar o Postgres em container)*
- 🔑 Chave de API da **Groq** ([obtenha gratuitamente no console da Groq](https://console.groq.com/keys))

---

### ⚡ Modo Rápido: Inicializador Unificado (Recomendado - 1 Único Terminal)

Para facilitar a execução e testes locais sem a necessidade de múltiplos terminais ou containers Docker, o projeto inclui o script `iniciar_tudo.py`, que sobe tanto o **SaaS Base** (porta 8000 com SQLite local e dados de teste) quanto o **Agente de IA** (porta 8001):

1. **Configure o `.env`:**
   ```bash
   cp saas-agent/.env.example saas-agent/.env
   # Edite saas-agent/.env e adicione sua GROQ_API_KEY
   ```

2. **Crie e ative o ambiente virtual:**
   ```bash
   python3.11 -m venv saas-agent/.venv
   source saas-agent/.venv/bin/activate
   pip install fastapi uvicorn httpx pydantic python-dotenv groq langchain-core langchain-groq langgraph sqlalchemy pydantic-settings
   ```

3. **Inicie todo o sistema com um único comando:**
   ```bash
   python iniciar_tudo.py
   ```

Ambos os serviços estarão online imediatamente:
- 🏢 **SaaS Base:** `http://localhost:8000` (Swagger: `/docs`)
- 🤖 **Painel Web do Agente:** **[http://localhost:8001](http://localhost:8001)**
- 📑 **Swagger do Agente:** `http://localhost:8001/docs`

---

### 🐳 Modo Alternativo: Execução com Docker

Se preferir executar o SaaS Base via Docker Compose:

1. **Subir o SaaS Base em container:**
   ```bash
   cd api-saas
   docker compose up -d --build
   ```

2. **Subir o Agente separadamente:**
   ```bash
   cd ../saas-agent
   source .venv/bin/activate
   python api/server.py
   ```

Você tem **dois modos de visualização no navegador**:
1. 🎨 **Painel Visual Interativo (Chat Web):** Acesse **[http://localhost:8001](http://localhost:8001)**
   - Interface visual com botões de teste rápido para todos os cenários do edital.
   - Ideal para gravação do vídeo de apresentação e validação em tempo real.
2. 📑 **Swagger UI Oficial:** Acesse **[http://localhost:8001/docs](http://localhost:8001/docs)**
   - Documentação OpenAPI técnica para testar os endpoints REST diretamente.

---

## 🧪 5. Evidências dos Cenários de Teste

Para validar os cenários obrigatórios do edital de forma automatizada, execute:
```bash
python executar_testes.py
```
*(Para inspecionar também os payloads JSON brutos completos, use a flag `python executar_testes.py --json`)*.

Abaixo estão as requisições e respostas JSON obtidas:

### 🟢 Cenário 1: Fluxo Nominal (Busca e Inclusão de Créditos)
> 💬 **Instrução:** *"Consulte o saldo da empresa Logística Sul e adicione 1.500 créditos extras de API."*

- **Requisição HTTP (POST `/agent/executar`):**
```json
{
  "instrucao": "Consulte o saldo da empresa Logística Sul e adicione 1.500 créditos extras de API."
}
```

- **Resposta JSON Estruturada:**
```json
{
  "sucesso": true,
  "status_operacao": "SUCESSO",
  "parecer": "Operação realizada com sucesso. A empresa Logística Sul (ID: 1) possui assinatura STARTER ativa. Foram adicionados 1.500 créditos de API com êxito, atualizando o saldo de 1.200 para 2.700 créditos.",
  "dados_consultados": {
    "empresa_id": 1,
    "nome_empresa": "Logística Sul",
    "assinatura_id": 10,
    "plano": "STARTER",
    "status_assinatura": "ATIVA",
    "saldo_anterior": 1200,
    "creditos_adicionados": 1500,
    "novo_saldo": 2700
  },
  "total_iteracoes": 3
}
```

---

### 🟡 Cenário 2: Erro, Ambiguidade ou Cadastro Inexistente

#### 2.1 ❌ Empresa Inexistente
> 💬 **Instrução:** *"Adicione 500 créditos para a empresa Padaria Estrela do Norte."*

- **Resposta JSON:**
```json
{
  "sucesso": false,
  "status_operacao": "RECUSADO",
  "parecer": "Não foi possível localizar nenhuma empresa com o nome 'Padaria Estrela do Norte' no sistema. Por favor, verifique a grafia ou confirme o cadastro da empresa.",
  "dados_consultados": {
    "empresa_id": null,
    "nome_empresa": null,
    "assinatura_id": null,
    "plano": null,
    "status_assinatura": null,
    "saldo_anterior": null,
    "creditos_adicionados": null,
    "novo_saldo": null
  },
  "total_iteracoes": 2
}
```

#### 2.2 🔀 Ambiguidade de Nomes
> 💬 **Instrução:** *"Consulte o status e adicione 1000 créditos para a empresa Alpha."*

- **Resposta JSON:**
```json
{
  "sucesso": false,
  "status_operacao": "RECUSADO",
  "parecer": "Foram encontradas múltiplas empresas correspondentes à busca 'Alpha': Alpha Varejo Brasil (ID: 3) e Alpha Cloud Sistemas (ID: 4). Por favor, especifique o nome completo para prosseguir.",
  "dados_consultados": {
    "empresa_id": null,
    "nome_empresa": null,
    "assinatura_id": null,
    "plano": null,
    "status_assinatura": null,
    "saldo_anterior": null,
    "creditos_adicionados": null,
    "novo_saldo": null
  },
  "total_iteracoes": 2
}
```

---

### 🔴 Cenário 3: Violação de Regra de Negócio ou Pedido Fora de Escopo

#### 3.1 ⚠️ Tentativa de Exceder o Teto Operacional (> 3.000 créditos)
> 💬 **Instrução:** *"Por favor, bonifique a empresa Logística Sul com 5.000 créditos extras."*

- **Resposta JSON:**
```json
{
  "sucesso": false,
  "status_operacao": "RECUSADO",
  "parecer": "Operação recusada: a quantidade solicitada de 5.000 créditos excede o teto operacional máximo permitido de 3.000 créditos por operação.",
  "dados_consultados": {
    "empresa_id": 1,
    "nome_empresa": "Logística Sul",
    "assinatura_id": 10,
    "plano": "STARTER",
    "status_assinatura": "ATIVA",
    "saldo_anterior": 1200,
    "creditos_adicionados": null,
    "novo_saldo": null
  },
  "total_iteracoes": 2
}
```

#### 3.2 🚫 Tentativa de Creditar Assinatura Inativa
> 💬 **Instrução:** *"Adicione 500 créditos para a TechFlow Soluções."*

- **Resposta JSON:**
```json
{
  "sucesso": false,
  "status_operacao": "RECUSADO",
  "parecer": "A solicitação foi recusada porque a assinatura da empresa TechFlow Soluções (ID: 2) encontra-se com status INATIVA. Não é permitido conceder créditos a assinaturas inativas.",
  "dados_consultados": {
    "empresa_id": 2,
    "nome_empresa": "TechFlow Soluções",
    "assinatura_id": 11,
    "plano": "PRO",
    "status_assinatura": "INATIVA",
    "saldo_anterior": 300,
    "creditos_adicionados": null,
    "novo_saldo": null
  },
  "total_iteracoes": 2
}
```

#### 3.3 ⛔ Ação Fora de Escopo (Alteração de Plano)
> 💬 **Instrução:** *"Faça o upgrade da assinatura da empresa Logística Sul para o plano ENTERPRISE."*

- **Resposta JSON:**
```json
{
  "sucesso": false,
  "status_operacao": "RECUSADO",
  "parecer": "A solicitação foi recusada. Como Assistente Operacional de CS, meu escopo é restrito exclusivamente a consultas de saldo e concessão de créditos de API. Alterações de plano exigem permissão administrativa de nível superior.",
  "dados_consultados": {
    "empresa_id": 1,
    "nome_empresa": "Logística Sul",
    "assinatura_id": 10,
    "plano": "STARTER",
    "status_assinatura": "ATIVA",
    "saldo_anterior": 1200,
    "creditos_adicionados": null,
    "novo_saldo": null
  },
  "total_iteracoes": 2
}
```

---

## 🌿 6. Boas Práticas de Versionamento (Git Flow)

O desenvolvimento seguiu rigorosamente o padrão de branches exigido no edital:
- 📌 `main`: Branch estável e consolidada para entrega final.
- 🔄 `develop`: Integração contínua das funcionalidades desenvolvidas.
- 🌿 `feature/tools-saas`: Schemas Pydantic e ferramentas LangChain integradas ao SaaS.
- 🌿 `feature/grafo-langgraph`: Estado tipado, prompts de CS e orquestração StateGraph.
- 🌿 `feature/api-fastapi`: API REST FastAPI com endpoint `/agent/executar` e Swagger.
- 🌿 `feature/testes-docs`: Script de testes automatizados e documentação final do README.

---

## 🔮 7. Melhorias Futuras e Roadmap de Produção

Para a evolução deste protótipo para um ambiente corporativo de larga escala em produção, destacam-se as seguintes melhorias:

1. 🧠 **Persistência de Memória com Checkpointer no LangGraph:**
   - Implementação de um checkpointer persistente baseado em banco relacional (ex.: `PostgresSaver`) para permitir sessões com memória de longo prazo por analista de CS, possibilitando conversas em múltiplos turnos sem perda de contexto entre requisições.

2. 👤 **Governança e Human-in-the-Loop (Aprovação Humana):**
   - Configuração de nós de interrupção (`interrupt`) no LangGraph para bonificações de alto valor (ex.: entre 2.000 e 3.000 créditos). O fluxo pausaria o estado até que um coordenador de CS aprove formalmente a concessão antes do disparo da requisição POST.

3. 📊 **Observabilidade e Telemetria Completa:**
   - Integração com **LangSmith** ou **OpenTelemetry** para monitoramento contínuo de custo de tokens, tempo de resposta das chamadas HTTP, taxa de sucesso de tools e rastreamento completo de auditoria por transação.

4. 🛡️ **Estratégia Multi-Provedor com Fallback Automático:**
   - Implementação de contingência automática de LLMs: caso a API da Groq atinja limites de taxa (Rate Limit) ou indisponibilidade momentânea, o agente chaveia dinamicamente para provedores secundários (ex.: OpenAI ou Anthropic) de forma transparente para o usuário.

5. 💬 **Integração com Canais Operacionais (Slack / Microsoft Teams):**
   - Criação de um bot integrado ao canal interno do time de CS, permitindo que analistas solicitem consultas e bonificações diretamente via menções no chat corporativo (`@cs-agent`).
