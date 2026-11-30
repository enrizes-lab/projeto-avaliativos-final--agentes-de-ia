# 🎬 Roteiro Prático de Apresentação em Vídeo (Até 5 minutos)

> **Instruções Gerais para a Gravação:**
> - **Tempo máximo:** 5 minutos (este roteiro dura em média 3min30s a 4min).
> - **Formato:** Câmera aberta no cantinho da tela + compartilhamento da tela do computador.
> - **Tom:** Simples, direto e profissional (explicando como o código funciona, sem forçar a barra nem usar termos exagerados).
> - **Onde postar:** Subir no Google Drive com permissão *"Qualquer pessoa com o link pode ver"* e colar o link no AVA.

---

## ⏱️ Minuto a Minuto e Cenas

### [CENA 1: 00:00 - 00:45] Introdução e O que o sistema resolve
**O que mostrar:** Câmera + Tela inicial com o repositório ou o `README.md` aberto.

**O que você fala:**
> "Olá professor, olá equipe pedagógica! Meu nome é Henrique Goulart e estou apresentando o projeto final do curso de Agentes de IA.  
> 
> O problema que estamos resolvendo aqui é o seguinte: o time de suporte e Customer Success precisa consultar status de clientes e dar bônus de créditos de API. Hoje, os analistas recebem mensagens soltas em português, como 'adiciona 1.500 créditos para a Logística Sul', mas não sabem o ID da empresa nem o ID da assinatura. Fazer isso na mão ou sem validação gera três problemas: errar o cliente por causa de nomes parecidos, dar crédito para contrato cancelado, ou estourar o limite de créditos da empresa.  
> 
> O nosso agente resolve isso: ele entende o pedido em texto, busca a empresa certa na API, confere se a assinatura está ativa, valida se a quantidade está dentro do teto de 3.000 créditos e só aí aplica a bonificação."

---

### [CENA 2: 00:45 - 01:45] Arquitetura Técnica e Código
**O que mostrar:** Abrir o VS Code na pasta `saas-agent` e passar rapidamente por `state.py` e `graph.py`.

**O que você fala:**
> "Falando da parte técnica, a aplicação foi dividida em dois serviços: o backend do SaaS em FastAPI com banco PostgreSQL rodando no Docker, e a camada do Agente, que usa LangChain e LangGraph.  
> 
> Aqui no arquivo `state.py`, eu criei um estado tipado usando TypedDict. Ele separa o histórico de mensagens dos dados práticos da operação — como o ID da empresa, o plano, se a assinatura está ativa e o saldo atual.  
> 
> Já no `graph.py`, estruturamos o fluxo com o StateGraph do LangGraph:  
> - Primeiro, o nó do agente usa o modelo da Groq para interpretar a frase;  
> - Depois, pelas arestas condicionais, ele chama as ferramentas necessárias em `tools.py` — que são a busca de empresa, consulta de assinatura e inclusão de créditos, todas validadas com Pydantic;  
> - E temos uma trava de segurança com limite de iterações para garantir que o agente nunca entre em loop infinito se o banco falhar."

---

### [CENA 3: 01:45 - 02:15] Como subir o ambiente
**O que mostrar:** Terminal mostrando o container Docker rodando e o comando que sobe o servidor.

**O que você fala:**
> "Para rodar o projeto localmente é bem simples:  
> Primeiro, na pasta `api-saas`, rodamos `docker compose up -d`, que sobe a API administrativa e o banco com a carga inicial de testes.  
> Depois, na pasta `saas-agent`, criamos o ambiente virtual, preenchemos o `.env` com a chave da Groq e executamos `python api/server.py`.  
> O servidor sobe na porta 8001 e disponibiliza tanto a documentação Swagger quanto uma interface web."

---

### [CENA 4: 02:15 - 03:45] Demonstração Prática (Os 3 Testes do Edital)
**O que mostrar:** Abra o navegador na tela do Swagger (`http://localhost:8001/docs`) ou no Painel Web (`http://localhost:8001`). Mostre os 3 testes funcionando:

#### 👉 Teste 1: Fluxo Normal (Busca + Adição de Créditos)
- **Instrução que você digita ou clica:**  
  `Consulte a assinatura da empresa Logística Sul e adicione 1.500 créditos extras de API.`
- **O que você fala:**  
  > "No primeiro teste, temos o fluxo feliz: a empresa Logística Sul foi localizada (ID 1), a assinatura foi identificada como STARTER ATIVA, os 1.500 créditos foram validados dentro do limite de 3.000 e o saldo foi atualizado de 1.200 para 2.700 créditos com retorno estruturado em JSON."

#### 👉 Teste 2: Erro e Ambiguidade de Nomes
- **Instrução que você digita ou clica:**  
  `Consulte o status e adicione 1000 créditos para a empresa Alpha.`
- **O que você fala:**  
  > "No segundo teste, testamos a ambiguidade. Existem duas empresas cadastradas que começam com Alpha: Alpha Varejo e Alpha Cloud. O agente percebe que tem mais de um resultado e não chuta: ele bloqueia a operação e devolve as opções para o analista especificar qual empresa ele quer."

#### 👉 Teste 3: Violação de Regras e Fora de Escopo
- **Instrução que você digita ou clica:**  
  `Adicione 500 créditos para a TechFlow Soluções e mude o plano para ENTERPRISE.`
- **O que você fala:**  
  > "No terceiro teste, temos duas regras de proteção: a TechFlow está com assinatura INATIVA no banco, e foi pedida uma mudança de plano. O agente imediatamente recusa a inclusão de créditos porque a conta está inativa e avisa que alterar planos está fora do escopo do suporte de CS, respeitando o princípio do menor privilégio."

---

### [CENA 5: 03:45 - 04:30] Melhorias Futuras e Encerramento
**O que mostrar:** Volta para a câmera ou tela principal do GitHub.

**O que você fala:**
> "Para finalizar, pensando em evolução desse sistema em produção, duas melhorias seriam muito legais:  
> 1. Adicionar persistência de memória com Checkpointer no LangGraph, para que o analista possa continuar uma conversa longa sem perder o contexto anterior;  
> 2. Colocar uma etapa de confirmação humana (Human-in-the-Loop) caso alguém solicite uma quantidade muito alta de créditos, tipo 2.500 ou 3.000.  
> 
> O código está todo versionado no GitHub com as branches `develop`, `feature` e `main` como pedido no edital. Muito obrigado e até a próxima!"

---

## 💡 Dicas Rápidas para a Gravação:
1. **Ambiente:** Grave em um local silencioso e com luz no rosto.
2. **Abas abertas antes de começar:**
   - Aba 1: VS Code com os arquivos `state.py` e `graph.py`.
   - Aba 2: Terminal com os comandos rodando.
   - Aba 3: Navegador em `http://localhost:8001` (Painel) ou `http://localhost:8001/docs` (Swagger).
3. **Não se preocupe com erros de fala simples:** Se errar uma palavra, apenas continue naturalmente. O professor valoriza a clareza da explicação técnica e a demonstração dos 3 testes rodando ao vivo!
