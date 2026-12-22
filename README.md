# Café System

Sistema de pedidos por tablet e de gestão (estoque e financeiro) para um café em Portugal.

> **English:** ordering and back-office system for a café. A tablet on each table lets customers browse the menu, place orders and call the waiter; the staff sees the orders at the counter, and the admin manages ingredients, recipes, batch production, stock, events and accounts. Backend in Python (FastAPI + PostgreSQL, raw SQL), developed test-first, with real authentication (opaque server-side sessions, Argon2id passwords, login lockout, per-table device tokens). Frontend in React + TypeScript; the read-only tablet menu, in three languages, is done.

**Estado:** em desenvolvimento. O backend já cobre pedidos, estoque, tablet, eventos, finanças e segurança, com **573 testes de API** e **19 testes de esquema em SQL** passando. A primeira tela, o **cardápio do tablet** em React e TypeScript, já mostra os dados reais da API; pedidos no tablet, balcão e painel do administrador ainda estão por fazer (veja o [roadmap](#roadmap)). O frontend ainda não tem testes automáticos.

## O que o projeto vai ser

- **Tablets nas mesas**, cada um ligado a uma mesa por um token de dispositivo. O cliente vê o cardápio em três idiomas (português de Portugal, inglês britânico e espanhol da Espanha), faz pedidos, vê os pedidos e o **valor a pagar** da própria mesa, vê os eventos da semana e do mês e chama o empregado. Nada mais: o tablet não navega nem faz login.
- **Tela fixa no balcão** que mostra os pedidos e as chamadas ao empregado, para a equipa.
- **Painel do administrador** com controle de estoque (ingredientes, receitas, produção), eventos, contas e controle financeiro.
- O desenho visual partiu de um protótipo feito no Base44, usado só como referência de design. O sistema real é este repositório.

## O que já funciona

**Cardápio do tablet (React + TypeScript)**
- Itens reais da API em cartões, com foto ou, na falta dela, a inicial do nome.
- **Três idiomas** (português, inglês e espanhol) para textos, preços, datas e nomes; sem tradução, aparece o português.
- **Categorias** e **busca que ignora acentos** (`acai` encontra `Açaí`). Categorias sem itens não mostram botão, e os itens sem categoria ficam em "Outros".
- **Carrossel dos próximos eventos**, sem biblioteca externa. Se os eventos falharem, o cardápio continua a funcionar.
- Mensagens próprias para menu a carregar, vazio ou com erro.

**Estoque e cardápio**
- Cadastro de **ingredientes**, sem duplicatas (`Farinha`, `farinha` e ` Farinha ` são o mesmo ingrediente), e **entradas de estoque** com quantidades decimais exatas e preço pago opcional.
- **Itens do cardápio** em três idiomas, com **receitas** e três modos de estoque (sem controle, feito na hora, feito em lote).
- **Categorias** em três idiomas e com ordem definida pelo administrador. Uma categoria com itens só pode ser apagada escolhendo para onde eles vão, e tudo muda numa única transação.
- **Produção em lote**: "fiz 20 biscoitos" soma 20 unidades prontas e desconta da receita os ingredientes gastos, tudo numa única transação (ou tudo é gravado, ou nada).
- **Histórico de movimentos de estoque** que não pode ser editado nem apagado, com **registro de quem fez cada ação** (venda, cancelamento, entrada, produção). Os saldos só mudam por esses movimentos.
- **Itens sem receita ficam escondidos do cliente**, o painel do administrador avisa "falta a receita" e o servidor recusa pedidos desses itens, mesmo que alguém tente pedir pelo número do item.
- **Alérgenos**: os 14 de declaração obrigatória na UE, definidos por item.

**Pedidos**
- Desconto de estoque na criação, avanço de estados, pagamento único e cancelamento: antes do preparo o estoque volta; depois de feito, o consumo é registrado como **desperdício**, e só o administrador pode cancelar nessa fase.
- **Mesas e chamadas ao empregado**, com uma única chamada pendente por mesa e por tipo.
- **Tablet da mesa**: faz pedidos (no máximo 5 aguardando por mesa), vê só os pedidos da própria mesa e o valor a pagar; quando o balcão paga, a conta volta a zero.
- **Eventos** do café: lista pública da semana ou do mês (no fuso de Lisboa) e gestão pelo administrador.
- **Finanças (só o administrador):** despesas (registar, listar por período e categoria, editar, apagar), faturação por dia, **margem bruta por item** e resumo de um período (faturação, despesas e resultado). O custo de cada ingrediente é o **último preço pago** nas entradas de estoque, e cada venda guarda o custo da receita no momento, por isso a margem de uma venda antiga não muda quando o fornecedor sobe o preço. Os dias são contados no fuso de Lisboa.

**Segurança**
- **Login com sessão opaca no servidor:** o token é aleatório, mostrado uma só vez, e o banco guarda apenas o hash (SHA-256); a sessão vale 12 horas e pode ser encerrada.
- **Senhas com Argon2id**, de 12 a 128 caracteres; troca de senha pelo próprio usuário e redefinição pelo administrador (que derruba as sessões da conta).
- **Bloqueio de login:** 5 senhas erradas seguidas bloqueiam o e-mail por 10 minutos, inclusive e-mails que não existem, para não revelar quais contas existem. Quando o e-mail não existe, o login ainda gasta o mesmo trabalho de verificação de senha, para o tempo de resposta não denunciar a conta.
- **Perfis separados**, `admin` e `staff` (o balcão), e **token por mesa** para os tablets.
- **Matriz de acesso testada:** um teste lista todas as 58 rotas com o seu nível de acesso e falha se uma rota nova for esquecida sem proteção.

### Rotas da API

Níveis de acesso: **pública** (qualquer pessoa), **conta** (qualquer usuário logado), **balcão** (`staff` ou `admin`), **admin** e **tablet** (cabeçalho `X-Device-Token`).

| Método | Rota | Acesso | O que faz |
|---|---|---|---|
| GET | `/`, `/health`, `/health/db` | pública | apresentação da API e verificações de saúde |
| GET | `/public/menu` | pública | cardápio do tablet, sem dados internos e sem itens sem receita |
| GET | `/public/events` | pública | eventos publicados da semana (padrão) ou do mês (`?range=month`) |
| GET | `/allergens` | pública | lista os 14 alérgenos da UE |
| POST | `/auth/login` | pública | entra com e-mail e senha e devolve o token de sessão |
| POST | `/auth/logout` | conta | encerra a sessão |
| GET | `/auth/me` | conta | mostra quem está logado |
| POST | `/auth/change-password` | conta | troca a própria senha |
| POST | `/orders` | balcão | lança um pedido para uma mesa e desconta o estoque |
| GET | `/orders`, `/orders/{id}` | balcão | lista os pedidos (filtros de estado e mesa), ou mostra um |
| PATCH | `/orders/{id}/status` | balcão | avança o estado do pedido |
| POST | `/orders/{id}/pay` | balcão | paga o pedido (pagar duas vezes dá 409) |
| POST | `/orders/{id}/cancel` | balcão | cancela; depois do preparo, só o administrador |
| GET | `/tables` | balcão | lista as mesas |
| POST | `/tables/{number}/calls` | balcão | chama o empregado para uma mesa |
| GET | `/calls` | balcão | lista as chamadas (pendentes, por padrão) |
| POST | `/calls/{id}/attend` | balcão | marca uma chamada como atendida |
| POST | `/device/orders` | tablet | o tablet faz um pedido para a própria mesa |
| GET | `/device/orders` | tablet | pedidos abertos da própria mesa |
| GET | `/device/bill` | tablet | valor a pagar da própria mesa |
| POST | `/device/calls` | tablet | o tablet chama o empregado |
| POST, GET | `/ingredients` | admin | cadastra e lista ingredientes |
| GET | `/ingredients/{id}` | admin | mostra um ingrediente com o seu estoque |
| POST | `/ingredients/{id}/entries` | admin | registra uma entrada de estoque (com preço, atualiza o custo do ingrediente) |
| POST, GET | `/menu-items` | admin | cadastra e lista os itens do cardápio (com `missing_recipe`) |
| GET | `/menu-items/{id}` | admin | mostra um item com a sua receita |
| PUT | `/menu-items/{id}/recipe` | admin | define (substitui) a receita de um item |
| PUT | `/menu-items/{id}/category` | admin | muda (ou tira) a categoria de um item |
| POST, GET | `/categories` | admin | cria e lista categorias, com o número de itens |
| PUT, DELETE | `/categories/{id}` | admin | edita ou apaga uma categoria (`?move_to=` diz para onde vão os itens) |
| PUT | `/menu-items/{id}/allergens` | admin | define (substitui) os alérgenos de um item |
| POST | `/menu-items/{id}/production` | admin | produz um lote de um item feito em lote |
| POST | `/tables` | admin | cadastra uma mesa |
| POST, DELETE | `/tables/{number}/device-token` | admin | gera (mostrado uma só vez) ou revoga o token do tablet |
| GET, POST | `/events` | admin | lista todos os eventos e cria um evento |
| PUT, DELETE | `/events/{id}` | admin | edita ou apaga um evento |
| GET, POST | `/users` | admin | lista e cria contas |
| POST | `/users/{id}/deactivate` | admin | desativa uma conta e encerra as sessões dela |
| POST | `/users/{id}/reset-password` | admin | redefine a senha de outra conta |
| POST, GET | `/expenses` | admin | regista uma despesa e lista (filtros `start`, `end`, `category`) |
| GET, PUT, DELETE | `/expenses/{id}` | admin | vê, edita ou apaga uma despesa |
| GET | `/finance/daily-revenue` | admin | faturação por dia de um período (`start`, `end`) |
| GET | `/finance/margins` | admin | margem bruta de cada item ativo |
| GET | `/finance/summary` | admin | faturação, despesas e resultado de um período |

Com o servidor ligado, a documentação interativa fica em `http://127.0.0.1:8000/docs`.

## Tecnologias

- **Python** com **FastAPI** e **Pydantic** (validação)
- **PostgreSQL**, acessado com **psycopg 3** (sem ORM, com SQL escrito à mão)
- **pwdlib (Argon2id)** para senhas
- **pytest** para os testes da API; testes de SQL para o esquema do banco
- **React** com **TypeScript** e **Vite** nas telas, com CSS Modules e fontes servidas pelo próprio site
- Planejado: **Playwright** para testes ponta a ponta

## Como rodar

Os comandos são para o PowerShell do Windows. Em Linux ou macOS, troque `.venv\Scripts\Activate.ps1` por `source .venv/bin/activate` e `Copy-Item` por `cp`.

**Pré-requisitos:** Python 3.13 ou mais novo (testado em 3.13 e 3.15) PostgreSQL 16 ou mais novo (testado em 16 e 19) e, para as telas, Node.js 22.12 ou mais novo.

### 1. Banco de dados

Duas bases separadas: `cafe_dev` para usar o sistema e `cafe_test` só para os testes, ambas com um usuário comum (`cafe_app`), e não com o superusuário.

```sql
CREATE USER cafe_app;
\password cafe_app
CREATE DATABASE cafe_dev  OWNER cafe_app ENCODING 'UTF8' TEMPLATE template0;
CREATE DATABASE cafe_test OWNER cafe_app ENCODING 'UTF8' TEMPLATE template0;
\q
```

Carregue o esquema nas duas, a partir da raiz do repositório (o `schema.sql` já traz tudo; **só em bases novas**):

```powershell
psql -U cafe_app -d cafe_dev  -v ON_ERROR_STOP=1 -f database/schema.sql
psql -U cafe_app -d cafe_test -v ON_ERROR_STOP=1 -f database/schema.sql
```

Numa base que **já existia** antes de uma mudança do esquema, aplique em vez disso as migrações numeradas de `database/migrations/`, cada uma **uma única vez**.

### 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Abra o `.env` e preencha `DB_PASSWORD` com a senha do `cafe_app`. O `.env` guarda segredos e **não vai para o Git**; o `.env.example` é só o molde.

Crie a primeira conta de administrador (a senha é pedida sem aparecer na tela):

```powershell
python -m app.create_admin voce@exemplo.pt
```

Ligue o servidor:

```powershell
python -m uvicorn app.main:app --reload
```

Em `http://127.0.0.1:8000/docs`, faça `POST /auth/login`, copie o **token** da resposta e cole-o no botão **Authorize** para usar as rotas protegidas. Para ligar um tablet, o administrador cadastra a mesa (`POST /tables`) e gera o token dela (`POST /tables/{number}/device-token`); o tablet o envia no cabeçalho `X-Device-Token`.

### 3. Frontend

Com o servidor do backend ligado, abra **outro terminal** na raiz do repositório:

```powershell
cd frontend
npm ci
npm run dev
```

O cardápio abre em `http://localhost:5173`. Numa base nova ele aparece vazio: crie categorias, itens e eventos em `http://127.0.0.1:8000/docs`. A porta é fixa porque a API só autoriza esse endereço (CORS); para outro endereço, defina `CORS_ORIGINS` no `.env` do backend.

### 4. Testes

Na pasta `backend`:

```powershell
python -m pytest
```

Os testes usam **só a `cafe_test`** e desfazem tudo no final (`ROLLBACK`). Os testes do esquema do banco rodam à parte, a partir da raiz do repositório:

```powershell
psql -U cafe_app -d cafe_test -v ON_ERROR_STOP=1 -f database/tests/schema_tests.sql
```

No frontend, a verificação é feita pelo ESLint e pelo TypeScript, na pasta `frontend`:

```powershell
npm run lint
npm run build
```

## Estrutura

```
cafe-system/
├── backend/
│   ├── app/            # a API: rotas, autenticação, configuração e conexão com o banco
│   ├── tests/          # testes da API (pytest)
│   ├── requirements.txt
│   └── .env.example    # molde das variáveis de ambiente
├── database/
│   ├── schema.sql      # esquema completo (tabelas, triggers, views)
│   ├── migrations/     # alterações numeradas para bases que já existiam
│   └── tests/          # testes do esquema em SQL
├── AGENTS.md           # contexto e regras de colaboração para assistentes de IA
└── frontend/
    └── src/
        ├── componentes/  # partes da tela, cada uma com o seu CSS
        ├── api.ts        # tipos e chamadas à API
        └── idioma.ts     # textos nos três idiomas
```

## Decisões de projeto

- **O saldo só muda por movimentos.** Cada entrada, produção, venda ou ajuste vira uma linha num histórico que não pode ser editado nem apagado, com o autor da ação; triggers do banco atualizam o saldo. Correções são novos movimentos de ajuste.
- **Quantidades e dinheiro em `NUMERIC`/`Decimal`**, nunca em `float`, para não acumular erros de arredondamento. Nos testes, as quantidades são enviadas como texto (`"2500.500"`) para preservar a precisão.
- **Sessão opaca no servidor, e não JWT.** Cada sessão é uma linha no banco: dá para encerrá-la na hora, desativar uma conta derruba as sessões dela, e o banco nunca guarda o token, só o hash.
- **Falhas de login precisam ficar gravadas.** A conexão com o banco desfaz tudo quando uma rota levanta uma exceção; por isso as rotas de login e de troca de senha *retornam* a resposta de erro em vez de levantá-la, e testes do "caminho real" (sem troca de conexão) provam que o bloqueio persiste.
- **Margem bruta, com o custo no momento da venda.** O preço ao cliente já inclui IVA, e a margem não o desconta: o IVA e a taxa aplicável devem ser combinados com um contabilista. O custo da receita é copiado para cada linha do pedido na hora da venda.
- **Nada do que já foi vendido se apaga.** Depois de uma venda, o pedido, o item e o ingrediente ficam presos pelo histórico de movimentos; o que sai do cardápio é arquivado, não apagado.
- **Uma regra, uma definição.** "Item sem receita" vive numa view do banco, e o cardápio, o painel e a criação de pedidos leem a mesma view.
- **Produção em lote numa única transação.** Se qualquer passo falhar, nada fica gravado. O `commit` acontece antes de a resposta ser enviada.
- **O estoque pode ficar negativo.** O café não deve recusar o registro de algo que já aconteceu; um saldo negativo indica uma contagem errada e aparece no alerta de estoque baixo.
- **Três modos de estoque:** sem controle (`none`, ex.: copo de vinho), feitos na hora (os ingredientes saem na venda) e feitos em lote (os ingredientes saem na produção, e a venda desconta unidades prontas).
- **Limites sem corrida:** o limite de 5 pedidos aguardando por mesa trava a linha da mesa antes de contar, para dois toques simultâneos não furarem o limite.
- **CORS com lista fechada.** A API só aceita chamadas de páginas em endereços autorizados, nunca `*`, e só com os métodos e cabeçalhos que o sistema usa.
- **Traduções conferidas pelo compilador.** Os textos em português definem o tipo; se faltar uma frase em inglês ou espanhol, o `build` falha.
- **A regra importante vive no banco**, e a API a complementa com mensagens claras.
- **Testes primeiro.** Cada funcionalidade nasce de um teste que falha, e a base de testes é separada e isolada por `ROLLBACK`.

## Como foi desenvolvido

O projeto foi feito de forma incremental, com testes escritos antes do código e commits pequenos, cada um sobre um assunto. Parte do código foi escrita com o auxílio de assistentes de IA: cada fatia nasce de uma especificação com testes que servem de contrato, o código é implementado por uma ferramenta de IA, e o diff é revisado antes de qualquer commit. A revisão inclui provar que os testes pegam erros, alterando o código de propósito e conferindo que algum teste falha. As decisões de projeto acima foram discutidas e entendidas passo a passo. O arquivo [`AGENTS.md`](AGENTS.md) descreve esse fluxo e as regras do projeto.

## Roadmap

- [x] Esquema do banco, com testes em SQL
- [x] Ingredientes e entradas de estoque
- [x] Itens do cardápio e receitas
- [x] Produção em lote
- [x] Pedidos (venda de itens feitos na hora e em lote, pagamento, cancelamento com devolução ou desperdício)
- [x] Mesas e chamadas ao empregado (uma única chamada pendente por mesa e por tipo)
- [x] Alérgenos por item e cardápio público
- [x] Login, perfis (administrador e equipa) e matriz de acesso testada
- [x] Tablet da mesa (token por mesa, pedidos, valor a pagar, chamada) e eventos
- [x] Bloqueio de login, troca e redefinição de senha, limite de pedidos por mesa
- [x] Itens sem receita escondidos do cliente e registro de quem fez cada movimento
- [x] Controle financeiro (despesas, faturação por dia, margem bruta e resumo)
- [x] Categorias do cardápio, com realocação de itens
- [x] Cardápio do tablet em três idiomas (só leitura), com categorias, busca e eventos
- [ ] Tablet: detalhe do item, pedido, valor a pagar e chamada ao empregado
- [ ] Telas do balcão e do administrador
- [ ] Preparar a publicação na nuvem (UE): HTTPS, domínio real no CORS, backup, `/docs` desligado, segredos fora do código
- [ ] Testes ponta a ponta, dados fictícios com análises e publicação

## Avisos

- **Não exponha o servidor à internet ainda.** A autenticação e o controle de acesso estão prontos, mas faltam, entre outras coisas, HTTPS e backup, que são o passo de publicação do roadmap.
- Este sistema controla pedidos, estoque e gestão. **Não substitui** um programa de faturação certificado, e o tratamento de IVA deve ser combinado com um contabilista.

## Autor

Samuel ([@FidelSamuel](https://github.com/FidelSamuel)) — projeto de portfólio, em desenvolvimento para o café da família em Portugal.
