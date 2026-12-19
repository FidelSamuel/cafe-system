# AGENTS.md — contexto para assistentes de IA

Este arquivo explica o projeto **Café System**, o estado em que ele está e **como colaborar com o usuário**. Leia-o inteiro antes de propor qualquer mudança. Leia também o `README.md`.

## 1. Quem é o usuário e como ajudar

O usuário é estudante de Ciências de Dados e usa este projeto como **portfólio para conseguir uma vaga**. Nível: intermediário em Python e banco de dados; sabe pouco de TypeScript/JavaScript (aulas há cerca de dois anos); está aprendendo Git/GitHub e testes. Fala **português do Brasil**.

O objetivo dele não é só ter o código pronto: é **entender cada parte e conseguir explicá-la numa entrevista**. Por isso, estas regras valem sempre:

1. **Explique o porquê antes do código**, em linguagem simples (analogias ajudam). Não entregue só comandos.
2. **Passos pequenos, um assunto por vez.** Em cada passo, diga o comando e **o que ele deve ver** ("previsão"). Peça que ele conte o resultado.
3. **Testes primeiro (TDD):** o teste é escrito antes do código, falha **pelo motivo certo** (confira a mensagem: 404 de rota inexistente é diferente de uma exceção), e só então vem o código mínimo, até ficar verde. Deixe o usuário **preencher lacunas simples** nos testes (códigos de status, números esperados) para aprender, e corrija com carinho.
4. **Nunca faça commit com teste vermelho.** Antes de cada commit: `python -m pytest`, depois `git status` (conferir que só os arquivos esperados entram; `.env` e `.venv` nunca aparecem). Use `git add` **com o nome dos arquivos**, **um assunto por commit**, mensagem em português no imperativo ("Adiciona…", "Corrige…").
5. **Decisões de produto ou de desenho que não estão neste arquivo: pergunte antes de decidir.** Se discordar de uma decisão já tomada, diga e explique, mas não mude em silêncio.
6. **Seja honesto.** Se não tiver certeza, diga. Verifique comportamentos contra a **versão instalada** das bibliotecas (já houve uma mudança de comportamento do FastAPI que quebraria o nosso `commit`).
7. **Entregue arquivos inteiros** quando a mudança tiver mais de duas edições (edições soltas confundem o usuário). Deixe claro o que é **comando de terminal** e o que é **conteúdo de arquivo**: já aconteceu de ele colar texto de arquivo no terminal.
8. Quando ele trouxer código de outra IA, **avalie com os testes** e com casos de borda novos, sem defender nem atacar nenhuma ferramenta.
9. Nunca peça nem exiba a senha do banco. O arquivo `.env` **nunca** vai para o Git.

## 2. O projeto

Sistema de pedidos por tablet e de gestão (estoque e financeiro) para o **café da irmã do usuário, em Portugal**.

- **Tablets nas mesas**, cada um ligado a um número de mesa, com o cardápio em **três idiomas** (pt-PT, en-GB, es-ES), fotos e botão "Chamar empregado".
- **Tela fixa no balcão** para a equipa, com os pedidos e as chamadas ao empregado (atualização por *polling*; o som exige um clique inicial do usuário no navegador, então terá um botão "Ativar alertas").
- **Painel do administrador:** ingredientes, receitas, produção, estoque e financeiro.
- Existe um **protótipo no Base44** (CaféGest), usado só como referência visual; o sistema real é este repositório.
- Stack prevista: Python (FastAPI, psycopg 3, pytest) no backend; **TypeScript** nas telas; PostgreSQL; testes ponta a ponta com Playwright (futuro).

## 3. Ambiente

- **Windows**, **PowerShell** (**não** como administrador), VS Code.
- Repositório: `C:\Users\Samuel\Documents\cafe-system` (GitHub: `FidelSamuel/cafe-system`).
- Python **3.15.2**, FastAPI 0.165, Pydantic 2, psycopg 3.3, pytest 9, `httpx2` (usado pelo `TestClient`), PostgreSQL **19**.
- Bases: `cafe_dev` (uso) e `cafe_test` (**só testes**). Usuário do banco: `cafe_app` (não é superusuário).
- Para retomar o trabalho:

```powershell
cd "$HOME\Documents\cafe-system\backend"
.venv\Scripts\Activate.ps1
python -m pytest
```

Estado esperado: **107 testes de API passando** (e 15 testes de esquema em SQL, até o T15; confirmar o `OK T15`). Se não passar, descubra o porquê **antes** de mexer em qualquer coisa.

- Para usar o `psql` numa janela nova: `$env:Path += ";C:\Program Files\PostgreSQL\19\bin"` e `$env:PGCLIENTENCODING = "UTF8"`. O terminal do Windows mostra acentos estragados na saída do `psql`, mas os dados estão corretos.

## 4. Estrutura e arquivos-chave

```
backend/app/config.py      # lê o .env (python-dotenv); variáveis DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
backend/app/db.py          # get_connection, get_db e o apelido DbConn
backend/app/main.py        # junta os routers e as rotas de saúde
backend/app/ingredients.py # ingredientes
backend/app/stock.py       # entradas de estoque
backend/app/menu_items.py  # itens do cardápio e receitas
backend/app/production.py  # produção em lote
backend/app/orders.py      # pedidos (criar, listar, avançar estado, pagar, cancelar)
backend/app/tables.py      # mesas
backend/app/waiter_calls.py # chamadas ao empregado
backend/app/allergens.py   # alérgenos (lista dos 14 e definição por item)
backend/app/public_menu.py # cardápio público (sem receita, custo nem estoque)
backend/tests/conftest.py  # fixtures conn e api (ver seção 7)
database/schema.sql        # esquema completo (fonte da verdade do banco)
database/tests/schema_tests.sql  # testes do esquema, dentro de BEGIN ... ROLLBACK
```

## 5. O que já está feito

Rotas: `GET /`, `/health`, `/health/db`; ingredientes (`POST/GET /ingredients`, `GET /ingredients/{id}`) e entradas (`POST /ingredients/{id}/entries`); itens do cardápio (`POST/GET /menu-items`, `GET /menu-items/{id}`, `PUT /menu-items/{id}/recipe`); produção em lote (`POST /menu-items/{id}/production`); pedidos (`POST/GET /orders`, `GET /orders/{id}`, `PATCH /orders/{id}/status`, `POST /orders/{id}/pay`, `POST /orders/{id}/cancel`); mesas (`POST/GET /tables`); chamadas ao empregado (`POST /tables/{n}/calls`, `GET /calls`, `POST /calls/{id}/attend`); alérgenos (`GET /allergens`, `PUT /menu-items/{id}/allergens`); cardápio público (`GET /public/menu`, só itens ativos e disponíveis, em ordem alfabética, nos três idiomas, sem dados internos).

Testes: **107 de API** (pytest) e 15 de esquema (SQL). Em 2026-12-18 foram fechados, um assunto por commit: a revisão de mesas e chamadas (limite do número da mesa, chamada em mesa desativada dá 404, `note` com no máximo 200 caracteres), o cancelamento depois do preparo como desperdício e o cardápio público com alérgenos.

## 6. Regras de domínio (não quebre)

- `menu_item.stock_mode`: `none` (nada controlado), `on_demand` (feito na hora: a venda desconta os ingredientes da receita) e `batch` (feito em lote: a **produção** desconta os ingredientes e soma `stock_quantity`, e a **venda** desconta unidades prontas).
- **Saldos só mudam por movimentos.** `ingredient.stock` e `menu_item.stock_quantity` nunca são editados à mão. A API **insere** linhas em `stock_movement` (ingredientes) e `item_stock_movement` (unidades prontas), e **triggers do banco** atualizam os saldos.
- Os movimentos são **só de acrescentar** (um trigger proíbe `UPDATE`/`DELETE`). Correção = novo movimento de tipo `ajuste`. Por isso as chaves estrangeiras vindas dos movimentos são `RESTRICT`: itens, ingredientes e usuários são **arquivados** (`active = FALSE`), nunca apagados.
- Sinais: `entrada` positiva; `saida`, `producao`, `venda`, `desperdicio` negativos; `ajuste` com qualquer sinal (≠ 0). `item_stock_movement` não tem `saida`.
- **O estoque pode ficar negativo** (decisão tomada): o café não deve recusar o registro de algo que já aconteceu; o saldo negativo aparece na view `low_stock_ingredient`.
- **Dinheiro e quantidades em `NUMERIC`/`Decimal`, nunca `float`.** Na API as quantidades saem como texto (`"2500.500"`).
- `ingredient.name` é único **sem diferenciar maiúsculas** (índice em `lower(name)`) e a API corta espaços nas pontas.
- O total do pedido **não é guardado**: vem da view `v_order_total`. Preço, nome e custo são **copiados para `order_item` no momento do pedido** (nunca confie em preço vindo do cliente).
- Estados do pedido só avançam: `pending < preparing < ready < delivered < paid`; pode saltar etapas, não voltar; `cancelled` vale a partir de qualquer estado menos `paid`; `paid` e `cancelled` são finais (um trigger impõe isso).
- Idiomas: colunas `_pt`, `_en`, `_es`; só o português é obrigatório.
- O esquema inclui os 14 alérgenos da UE (tabelas `allergen` e `menu_item_allergen`).
- Este sistema **não substitui** programa de faturação certificado (AT, em Portugal); o IVA deve ser tratado com um contabilista.
- **Pedidos:** o estoque é descontado **na criação** do pedido (`stock_deducted`). Item `on_demand` desconta os ingredientes da receita; item `batch` desconta unidades prontas; item `none` não desconta nada. **Item `on_demand` sem receita é recusado (409)**, e item indisponível também (409).
- **Pagamento:** só quem não está pago nem cancelado pode ser pago (um único `UPDATE` condicional). Pagar duas vezes é 409.
- **Cancelamento:** pedido pago não cancela (409); cancelar duas vezes é 409 e não devolve estoque duas vezes.
- **DECISÃO DO USUÁRIO (implementada em 2026-12-18):** cancelar um pedido **antes do preparo** (`pending`) devolve o estoque; cancelar **depois de feito** (`preparing`, `ready` **ou `delivered`**) **não devolve**: os ingredientes já foram gastos, então o consumo passa a constar como **desperdício**. (Pode acontecer de outro cliente comprar a bebida pronta, mas é raro; o usuário prefere registrar como desperdício.) Desenho: inserir o ajuste que reverte a venda e, em seguida, um movimento `desperdicio` com a mesma quantidade (saldo final igual, rastro preservado, ambos com o `order_id` e o `menu_item_id`); o `stock_deducted` continua `true` nesse caso e vira `false` só quando o estoque é devolvido. Pedido `paid` continua sem poder ser cancelado (409). Os testes-contrato estão em `backend/tests/test_orders_cancel_waste.py`.
- **Chamadas ao empregado:** uma única chamada pendente por mesa e por tipo (índice parcial único `waiter_call_one_pending_key`); atendida a chamada, uma nova pode ser aberta.

## 7. Padrões de código

- SQL escrito à mão com `psycopg`, **sempre com `%s` e parâmetros separados**. Nunca monte SQL com texto vindo de fora. (Constantes do próprio código, como a lista de colunas, podem ir em f-string.)
- As rotas recebem a conexão por `conn: DbConn`. O `DbConn` usa `scope="function"` para que o **commit aconteça antes de a resposta ser enviada**. Sem isso, no FastAPI atual o código depois do `yield` roda **depois** da resposta.
- Códigos de resposta: `201` ao criar, `200` ao consultar ou substituir (`PUT`), `404` quando o recurso não existe, `409` para conflito com o estado atual (nome repetido, modo de item incompatível), `422` para dados que não fazem sentido.
- Testes de API usam a fixture `api` (um `TestClient` cuja `get_db` é trocada pela conexão `conn` do teste) e terminam com `ROLLBACK`. **Todos os testes usam `cafe_test`** (o `conftest.py` força isso). Os dados do teste devem ser criados **pela API** sempre que a rota existir.
- Funções auxiliares dos testes não começam com `test_`.
- **Todo teste de 404 confere também o campo `detail`**, porque rota inexistente também devolve 404 (falso verde).
- Apelidos de tipo com `TypeAlias` explícito (o Pylance reclamava de `DbConn` sem isso).

## 8. Armadilhas já encontradas

- **Nunca chame `conn.commit()` nem `conn.transaction()` dentro de uma rota.** O `transaction()` mais externo faz commit e **quebraria o isolamento dos testes** (os dados ficariam gravados em `cafe_test`). Quem faz commit é o `get_db`.
- Mudou o `schema.sql`? Atualize também as bases existentes com o comando `ALTER`/`CREATE` avulso (`cafe_dev` e `cafe_test`), e **valide o `schema.sql` numa base descartável** (índices só podem vir depois da tabela que indexam).
- Dados de `cafe_dev` com movimentos **não podem ser apagados** (por desenho). Para recomeçar, recrie a base.
- `.fetchone()` pode devolver `None`.
- Nos testes de saldo, cuidado para não confundir **o que foi consumido** com **o que sobrou**.
- Falhas de conexão com o banco nos testes costumam ser: serviço do PostgreSQL desligado ou `.env` errado.
- VS Code em "Modo Restrito" ou aberto como administrador causa avisos falsos do Pylance; a pasta deve ser confiável e o editor aberto num PowerShell normal.
- **Ordem de travas (deadlock):** pedidos que mexem nas mesmas linhas devem travá-las **sempre na mesma ordem**: itens do cardápio em ordem crescente de id, depois ingredientes em ordem crescente de id (o cancelamento segue a mesma ordem). Dois pedidos com os mesmos itens em ordem oposta já provocaram `DeadlockDetected` num teste.
- **Mudança de estado: use `UPDATE ... WHERE status NOT IN (...)` condicional**, e não "ler e depois gravar". O trigger de transições ignora quando o estado não muda (`paid` para `paid`), então só a checagem na consulta impede pagar duas vezes.
- **Capture só o erro esperado** (`psycopg.errors.RaiseException` para o trigger de transições); `psycopg.Error` esconderia falhas reais do banco.
- `now()` é o mesmo para todas as linhas de uma transação: listas ordenadas por data precisam de desempate por `id`.

## 9. Próximos passos sugeridos

Sugestões de desenho (o usuário decide):

1. **Login e perfis** (`app_user`: `admin` e `staff`; senha com hash). Separar o **cardápio público** (sem receita nem quantidade em estoque) das rotas do administrador. Hoje **nenhuma rota tem autenticação**: qualquer um paga, cancela ou lista pedidos.
2. `GET /orders` sem limite e com três consultas por pedido: acrescentar `limit` antes de a tela do balcão consultá-lo com frequência.
3. **Financeiro:** despesas (`expense`), faturação por dia (`daily_revenue`), margem por item (`menu_item_margin`).
4. **Telas em TypeScript** (tablet, balcão, administrador), com i18n dos três idiomas.
5. Um teste de integração do caminho **real** de `get_db` (sem a troca de dependência), numa base descartável.
6. Quando houver mais para mostrar: dados fictícios com análises (é um projeto de Ciências de Dados), testes ponta a ponta e publicação.

Pendências de arrumação: apagar a pasta antiga `C:\Windows\System32\cafe-system` (pelo Explorador de Arquivos) e manter o `docs/aprendizados.md` com uma frase do usuário por sessão.

## 10. Trabalho com mais de uma IA

O usuário usa mais de um assistente, com papéis diferentes:

- **Claude (em conversa com o usuário):** arquiteto, professor e revisor. **Sugere** o desenho (quem decide é o usuário), escreve a especificação e os **testes**, revisa diffs e explica. O usuário traz para ele os resultados das outras ferramentas.
- **Outras ferramentas (agentes de terminal ou chats):** **executoras**. Implementam tarefas pequenas e já especificadas.

**Se você é executor:**

1. Os testes que o usuário trouxer são o **contrato**. **Não os altere** nem enfraqueça um `assert`. Se achar que um teste está errado, diga e explique, sem editá-lo.
2. Faça o **mínimo** para os testes passarem. Não refatore nem acrescente funcionalidades fora da tarefa.
3. Não mude o esquema do banco sem avisar. Se mudar, atualize `database/schema.sql` **e** liste os comandos para as bases existentes (`cafe_dev` e `cafe_test`).
4. **Não faça commit nem push.** O usuário revisa o `git diff` e faz o commit.
5. Ao terminar, entregue o relatório abaixo, completo, para o usuário levar ao Claude.

**Relatório de sessão (modelo):**

```
RELATÓRIO DE SESSÃO
Tarefa:
Resultado final do pytest:
Arquivos criados ou alterados:
Decisões que tomei (e por quê):
O que deixei de fora ou não consegui:
Dúvidas para o usuário ou para o Claude:
Comandos de banco a rodar nas bases existentes (se houver):
git status:
```

**Se você é o Claude:** numa conversa nova você pode não ter o histórico anterior. Trabalhe a partir deste arquivo, do relatório, do `git log --oneline -5`, do resultado do `pytest` e do `git diff` que o usuário trouxer. Ao revisar, transforme cada achado em um **teste que falha**, para prová-lo.
