# Café System

Sistema de pedidos por tablet e de gestão (estoque e financeiro) para um café em Portugal.

> **English:** ordering and back-office system for a café. Tablets on each table send orders to the staff; the admin side tracks ingredient stock (with recipes and batch production) and finances. Backend in Python (FastAPI + PostgreSQL), developed test-first.

**Estado:** em desenvolvimento. O backend já cobre estoque, pedidos, mesas, chamadas ao empregado, alérgenos e cardápio público, com **107 testes de API passando**; o login e as telas ainda estão por fazer (veja o [roadmap](#roadmap)).

## O que o projeto vai ser

- **Tablets nas mesas**, cada um ligado a um número de mesa, com o cardápio em três idiomas (português de Portugal, inglês britânico e espanhol da Espanha), fotos e botão para chamar o empregado.
- **Tela fixa no balcão** que mostra os pedidos e as chamadas ao empregado.
- **Painel do administrador** com controle de estoque (ingredientes, receitas, produção) e controle financeiro.
- O desenho visual partiu de um protótipo feito no Base44, usado só como referência de design. O sistema real é este repositório.

## O que já funciona

- Cadastro de **ingredientes**, sem duplicatas (`Farinha`, `farinha` e ` Farinha ` são o mesmo ingrediente).
- **Entradas de estoque** com quantidades decimais exatas e preço pago opcional.
- Cadastro de **itens do cardápio** (nomes em três idiomas, preço, modo de estoque) e definição de **receitas**.
- **Produção em lote**: "fiz 20 biscoitos" soma 20 unidades prontas e desconta da receita os ingredientes gastos, tudo numa única transação (ou tudo é gravado, ou nada).
- **Histórico de movimentos de estoque** que não pode ser editado nem apagado, e saldos que só mudam por esses movimentos.
- **Pedidos** com desconto de estoque na criação conforme o modo do item, avanço de estados, pagamento único e cancelamento: antes do preparo o estoque volta; depois de feito, o consumo é registrado como **desperdício**.
- **Mesas e chamadas ao empregado**, com uma única chamada pendente por mesa e por tipo.
- **Alérgenos**: os 14 de declaração obrigatória na UE, definidos por item.
- **Cardápio público** para o tablet: só itens ativos e disponíveis, em ordem alfabética, nos três idiomas, com preço, foto e alérgenos, sem expor receita, custo nem quantidade em estoque.
- Esquema do banco com alertas de estoque baixo e relatórios prontos (faturação por dia, margem por item).

### Rotas da API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/`, `/health`, `/health/db` | apresentação da API e verificações de saúde |
| POST | `/ingredients` | cadastra um ingrediente |
| GET | `/ingredients`, `/ingredients/{id}` | lista os ingredientes, ou mostra um com o seu estoque |
| POST | `/ingredients/{id}/entries` | registra uma entrada de estoque |
| POST | `/menu-items` | cadastra um item do cardápio |
| GET | `/menu-items`, `/menu-items/{id}` | lista os itens (sem receita), ou mostra um com a sua receita |
| PUT | `/menu-items/{id}/recipe` | define (substitui) a receita de um item |
| POST | `/menu-items/{id}/production` | produz um lote de um item feito em lote |
| POST | `/orders` | cria um pedido e desconta o estoque conforme o modo de cada item |
| GET | `/orders`, `/orders/{id}` | lista os pedidos (com filtros de estado e mesa), ou mostra um |
| PATCH | `/orders/{id}/status` | avança o estado do pedido |
| POST | `/orders/{id}/pay` | paga o pedido (pagar duas vezes dá 409) |
| POST | `/orders/{id}/cancel` | cancela: antes do preparo devolve o estoque, depois vira desperdício |
| POST | `/tables` | cadastra uma mesa |
| GET | `/tables` | lista as mesas |
| POST | `/tables/{number}/calls` | chama o empregado para uma mesa |
| GET | `/calls` | lista as chamadas (pendentes, por padrão) |
| POST | `/calls/{id}/attend` | marca uma chamada como atendida |
| GET | `/allergens` | lista os 14 alérgenos da UE |
| PUT | `/menu-items/{id}/allergens` | define (substitui) os alérgenos de um item |
| GET | `/public/menu` | cardápio público do tablet, sem dados internos |

Com o servidor ligado, a documentação interativa fica em `http://127.0.0.1:8000/docs`.

## Tecnologias

- **Python** com **FastAPI** e **Pydantic** (validação)
- **PostgreSQL**, acessado com **psycopg 3** (sem ORM, com SQL escrito à mão)
- **pytest** para os testes da API; testes de SQL para o esquema do banco
- Planejado: **TypeScript** nas telas (tablet, balcão, administrador) e **Playwright** para testes ponta a ponta

## Como rodar

Os comandos são para o PowerShell do Windows. Em Linux ou macOS, troque `.venv\Scripts\Activate.ps1` por `source .venv/bin/activate` e `Copy-Item` por `cp`.

**Pré-requisitos:** Python 3.12 ou mais novo (desenvolvido em 3.15) e PostgreSQL 16 ou mais novo (desenvolvido em 19).

### 1. Banco de dados

Duas bases separadas: `cafe_dev` para usar o sistema e `cafe_test` só para os testes, ambas com um usuário comum (`cafe_app`), e não com o superusuário.

```powershell
psql -U postgres
```

```sql
CREATE USER cafe_app;
\password cafe_app
CREATE DATABASE cafe_dev  OWNER cafe_app ENCODING 'UTF8' TEMPLATE template0;
CREATE DATABASE cafe_test OWNER cafe_app ENCODING 'UTF8' TEMPLATE template0;
\q
```

Carregue o esquema nas duas, a partir da raiz do repositório:

```powershell
psql -U cafe_app -d cafe_dev  -v ON_ERROR_STOP=1 -f database/schema.sql
psql -U cafe_app -d cafe_test -v ON_ERROR_STOP=1 -f database/schema.sql
```

### 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Abra o `.env` e preencha `DB_PASSWORD` com a senha do `cafe_app`. O `.env` guarda segredos e **não vai para o Git**; o `.env.example` é só o molde.

```powershell
python -m uvicorn app.main:app --reload
```

### 3. Testes

```powershell
python -m pytest
```

Os testes usam **sempre** a base `cafe_test`, e cada teste roda numa transação que é desfeita no final, então a base não fica suja. Os testes do esquema em SQL (também numa transação com `ROLLBACK`):

```powershell
psql -U cafe_app -d cafe_test -v ON_ERROR_STOP=1 -f database/tests/schema_tests.sql
```

## Estrutura

```
cafe-system/
├── backend/
│   ├── app/            # a API: rotas, configuração e conexão com o banco
│   ├── tests/          # testes da API (pytest)
│   ├── requirements.txt
│   └── .env.example    # molde das variáveis de ambiente
├── database/
│   ├── schema.sql      # esquema completo (tabelas, triggers, views)
│   └── tests/          # testes do esquema em SQL
├── docs/               # documentação e notas de aprendizado (a fazer)
└── frontend/           # telas em TypeScript (a fazer)
```

## Decisões de projeto

- **O saldo só muda por movimentos.** Cada entrada, produção, venda ou ajuste vira uma linha num histórico que não pode ser editado nem apagado; triggers do banco atualizam o saldo. Correções são novos movimentos de ajuste.
- **Quantidades e dinheiro em `NUMERIC`/`Decimal`**, nunca em `float`, para não acumular erros de arredondamento. Nos testes, as quantidades são enviadas como texto (`"2500.500"`) para preservar a precisão.
- **Produção em lote numa única transação.** Se qualquer passo falhar, nada fica gravado. O `commit` acontece antes de a resposta ser enviada.
- **O estoque pode ficar negativo.** O café não deve recusar o registro de algo que já aconteceu; um saldo negativo indica uma contagem errada e aparece no alerta de estoque baixo.
- **Três modos de estoque:** sem controle (`none`, ex.: copo de vinho), feitos na hora (os ingredientes saem na venda) e feitos em lote (os ingredientes saem na produção, e a venda desconta unidades prontas).
- **A regra importante vive no banco**, e a API a complementa com mensagens claras (por exemplo, o nome do ingrediente é único sem diferenciar maiúsculas, tanto na API quanto num índice do banco).
- **Testes primeiro.** Cada funcionalidade nasce de um teste que falha, e a base de testes é separada e isolada por `ROLLBACK`.

## Como foi desenvolvido

O projeto foi feito de forma incremental, com testes escritos antes do código e commits pequenos, cada um sobre um assunto. Parte do código foi escrita com o auxílio de assistentes de IA; todo código passou por revisão e foi coberto por testes, e as decisões de projeto acima foram discutidas e entendidas passo a passo.

## Roadmap

- [x] Esquema do banco, com testes em SQL
- [x] Ingredientes e entradas de estoque
- [x] Itens do cardápio e receitas
- [x] Produção em lote
- [x] Pedidos (venda de itens feitos na hora e em lote, pagamento, cancelamento com devolução ou desperdício)
- [x] Mesas e chamadas ao empregado (uma única chamada pendente por mesa e por tipo)
- [x] Alérgenos por item e cardápio público
- [ ] Login e perfis (administrador e equipa); cardápio público separado da área do administrador
- [ ] Controle financeiro (despesas, faturação, margem)
- [ ] Telas em TypeScript: tablet da mesa, balcão e administrador
- [ ] Testes ponta a ponta, dados fictícios com análises e publicação

## Avisos

- **Ainda não há autenticação:** as rotas estão abertas, então o sistema não deve ser exposto à internet nesta fase.
- Este sistema controla pedidos, estoque e gestão. **Não substitui** um programa de faturação certificado, e o tratamento de IVA deve ser combinado com um contabilista.

## Autor

Samuel ([@FidelSamuel](https://github.com/FidelSamuel)) — projeto de portfólio, em desenvolvimento para o café da família em Portugal.
