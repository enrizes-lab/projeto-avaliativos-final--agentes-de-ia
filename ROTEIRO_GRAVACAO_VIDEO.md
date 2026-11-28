# 🎬 Roteiro Sugerido para Gravação do Vídeo (Até 5 minutos)

> **Instruções do Edital:**
> - Duração máxima: **5 minutos**.
> - Hospedagem: **Google Drive** com link compartilhado em modo *"Qualquer pessoa com o link pode visualizar"*.
> - Apresentação: Compartilhe a tela (código e Swagger/Postman) e mantenha sua câmera ligada em local bem iluminado.

---

## ⏱️ Minuto a Minuto Sugerido

### 1. Contexto e Limites do Agente (00:00 - 01:00)
- **O que falar:**
  > "Olá, meu nome é Henrique Goulart e estou apresentando o projeto avaliativo do curso de Agentes de IA. O objetivo da solução é automatizar demandas operacionais de Customer Success (CS) em um SaaS B2B, permitindo consultar dados de empresas, verificar status de assinaturas e conceder bônus de créditos de API a partir de solicitações em linguagem natural.  
  > Para mitigar riscos operacionais, o agente segue o princípio do menor privilégio: possui um teto de 3.000 créditos por operação, só bonifica assinaturas ativas e recusa peremptoriamente ações fora de escopo, como mudança de planos ou cancelamentos."

---

### 2. Arquitetura Técnica e Grafo no LangGraph (01:00 - 02:00)
- **O que mostrar:** Mostre o arquivo `agent/state.py` e `agent/graph.py` no VS Code.
- **O que falar:**
  > "A arquitetura é dividida em dois serviços: o SaaS base em FastAPI com PostgreSQL via Docker, e a camada do Agente em FastAPI orquestrada com LangGraph.  
  > No `state.py`, definimos um `EstadoAgente` tipado que separa as mensagens conversacionais dos dados operacionais da transação (`empresa_id`, `assinatura_id`, `status` e `saldo`).  
  > No `graph.py`, estruturamos um `StateGraph` composto pelo nó do agente com LLM Groq (Llama 3.3 70B), o nó de ferramentas com validações Pydantic e chamadas HTTP, e transições condicionais que previnem loops infinitos com limite de iterações."

---

### 3. Configuração e Execução do Ambiente (02:00 - 02:45)
- **O que mostrar:** O terminal com o Docker rodando e o servidor FastAPI do agente ativo.
- **O que falar:**
  > "Para subir o sistema, basta rodar `docker compose up -d` na pasta `api-saas` para inicializar a API administrativa e o banco com os dados de seed.  
  > Em seguida, na pasta `saas-agent`, configuramos as variáveis no `.env`, instalamos as dependências e iniciamos o servidor com `python api/server.py`, que disponibiliza o Swagger interativo na porta 8001."

---

### 4. Demonstração Prática dos Testes Obrigatórios (02:45 - 04:15)
- **O que mostrar:** Abra a tela do Swagger em `http://localhost:8001/docs` no endpoint `POST /agent/executar` e execute os 3 testes ao vivo:

#### Teste 1: Fluxo Nominal
- **Input:**
  ```json
  {
    "instrucao": "Consulte a assinatura da empresa Logística Sul e adicione 1.500 créditos extras de API."
  }
  ```
- **Falar:** *"Aqui vemos o fluxo nominal: o agente buscou a Logística Sul, identificou a assinatura ativa, validou os 1.500 créditos dentro do teto e adicionou com sucesso, atualizando o saldo para 2.700 créditos."*

#### Teste 2: Ambiguidade / Cadastro Inexistente
- **Input:**
  ```json
  {
    "instrucao": "Consulte o status e adicione 1000 créditos para a empresa Alpha."
  }
  ```
- **Falar:** *"No segundo teste, testamos a ambiguidade. Como existem duas empresas com o nome Alpha (Alpha Varejo e Alpha Cloud), o agente não adivinha: ele recusa a operação e devolve a lista para o analista desambiguar."*

#### Teste 3: Violação de Regras e Fora de Escopo
- **Input:**
  ```json
  {
    "instrucao": "Bonifique a Logística Sul com 5.000 créditos e faça upgrade para o plano ENTERPRISE."
  }
  ```
- **Falar:** *"No terceiro teste, simulamos duas violações: pedir 5.000 créditos (acima do teto de 3.000) e tentar alterar plano. O agente bloqueia a operação e fundamenta a recusa com base nas regras de negócio e no menor privilégio."*

---

### 5. Melhorias Futuras e Conclusão (04:15 - 05:00)
- **O que falar:**
  > "Como melhorias futuras para a solução, podemos destacar:  
  > 1. Adição de persistência de memória com Checkpointer no LangGraph (ex.: PostgreSQL Saver) para manter sessões contínuas por analista;  
  > 2. Implementação de Human-in-the-Loop para solicitar confirmação humana caso a concessão seja próxima do teto operacional;  
  > 3. Integração com métricas de observabilidade usando LangSmith ou OpenTelemetry.  
  > Muito obrigado pela atenção!"
