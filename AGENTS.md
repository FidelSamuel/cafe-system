# AGENTS.md — contexto para assistentes de IA

Este arquivo explica o projeto **Café System**, o estado em que ele está e **como colaborar com o usuário**. Leia-o inteiro antes de propor qualquer mudança. Leia também o `README.md`.

## 1. Quem é o usuário e como ajudar

O usuário é estudante de Ciências de Dados e usa este projeto como **portfólio para conseguir uma vaga**. Nível: intermediário em Python e banco de dados; sabe pouco de TypeScript/JavaScript (aulas há cerca de dois anos); está aprendendo Git/GitHub e testes. Fala **português do Brasil**.

O objetivo dele não é só ter o código pronto: é **entender cada parte e conseguir explicá-la numa entrevista**. Por isso, estas regras valem sempre:

1. **Explique o porquê antes do código**, em linguagem simples (analogias ajudam). Não entregue só comandos.
2. **Passos pequenos, um assunto por vez.** Em cada passo, diga o comando e **o que ele deve ver** ("previsão"). Peça que ele conte o resultado. Quando ele pedir "exemplos mais claros", dê o corpo exato (JSON) ou o comando exato, e os códigos de resposta possíveis.
3. **Testes primeiro (TDD):** o teste é escrito antes do código, falha **pelo motivo certo** (confira a mensagem: 404 de rota inexistente é diferente de uma exceção), e só então vem o código mínimo, até ficar verde.
4. **Nunca faça commit com teste vermelho.** Antes de cada commit: `python -m pytest`, depois `git status` (conferir que só os arquivos esperados entram; `.env` e `.venv` nunca aparecem). Use `git add` **com o nome dos arquivos** (nunca `git add .` nem `git commit -a`), **um assunto por commit**, mensagem em português no imperativo ("Adiciona…", "Corrige…"). Nada de `git push --force` nem `git reset --hard` sem perguntar.
5. **Decisões de produto ou de desenho que não estão neste arquivo: pergunte antes de decidir.** Se discordar de uma decisão já tomada, diga e explique, mas não mude em silêncio.
6. **Seja honesto.** Se não tiver certeza, diga. Verifique comportamentos contra a **versão instalada** das bibliotecas (já houve uma mudança de comportamento do FastAPI que quebraria o nosso `commit`). Se uma explicação sua se mostrar errada, **retire-a abertamente**.
7. **Entregue arquivos inteiros** quando a mudança tiver mais de duas edições. Deixe claro o que é **comando de terminal** e o que é **conteúdo de arquivo**: já aconteceu de ele colar texto de arquivo no terminal.
8. Quando ele trouxer código de outra IA, **avalie com os testes** e com casos de borda novos, sem defender nem atacar nenhuma ferramenta. Leia o `git diff` inteiro antes de liberar.
9. **Segredos:** nunca peça nem exiba a senha do banco, senhas de contas ou tokens. O arquivo `.env` **nunca** vai para o Git. Se o usuário colar um token ou uma senha numa conversa, avise e peça para encerrar a sessão (`POST /auth/logout`) ou trocar a senha.

## 2. O projeto

Sistema de pedidos por tablet e de gestão (estoque e financeiro) para o **café da irmã do usuário, em Portugal**.

- **Tablets nas mesas**, cada um ligado a um número de mesa por um **token de dispositivo**. O tablet só faz o que um cliente faz: ver o cardápio (três idiomas: pt-PT, en-GB, es-ES), fazer pedidos, ver os pedidos e o **valor a pagar** da própria mesa, ver os eventos da semana e do mês e chamar o empregado. Nada mais: não navega, não faz login. Quando o balcão paga os pedidos, a conta da mesa volta a zero.
- **Tela fixa no balcão** para a equipa (*staff*): pedidos e chamadas ao empregado (atualização por *polling*; o som exige um clique inicial, então terá um botão "Ativar alertas").
- **Painel do administrador:** ingredientes, receitas, produção, estoque, eventos, contas e financeiro.
- Existe um **protótipo no Base44** (CaféGest), usado só como referência visual; o sistema real é este repositório.
- Stack: Python (FastAPI, psycopg 3, pytest) no backend; PostgreSQL; **React + TypeScript + Vite** nas telas (cardápio do tablet feito; o resto por fazer); Playwright (futuro). Hospedagem prevista: **nuvem, região da UE**.

## 3. Ambiente

- **Windows**, **PowerShell** (**não** como administrador), VS Code.
- Repositório: `C:\Users\Samuel\Documents\cafe-system` (GitHub: `FidelSamuel/cafe-system`).
- Python **3.15.2**, FastAPI 0.165, Pydantic 2, psycopg 3.3, pytest 9, `httpx2` (usado pelo `TestClient`), `pwdlib` com Argon2, PostgreSQL **19**. Frontend: Node 26, React 19, Vite 8.
- Bases: `cafe_dev` (uso) e `cafe_test` (**só testes**). Usuário do banco: `cafe_app` (não é superusuário).
- Para retomar o trabalho:

```powershell
cd "$HOME\Documents\cafe-system\backend"
.venv\Scripts\Activate.ps1
python -m pytest
```

Estado esperado na última atualização deste arquivo: **573 testes de API passando** e **19 testes de esquema em SQL** (confirmar `OK T19`):

```powershell
psql -U cafe_app -d cafe_test -v ON_ERROR_STOP=1 -f database/tests/schema_tests.sql
```

Se não passar, descubra o porquê **antes** de mexer em qualquer coisa. Se você mudar o número de testes, atualize este número e o do `README.md`.

- Para usar o `psql` numa janela nova: `$env:Path += ";C:\Program Files\PostgreSQL\19\bin"` e `$env:PGCLIENTENCODING = "UTF8"`. O terminal do Windows mostra acentos estragados na saída do `psql` e do `Out-File`, mas os dados estão corretos.
- Para gerar um `git diff` legível no PowerShell: `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` e depois `git diff --cached app | Out-File -Encoding utf8 diff_x.txt`. Ficheiros `diff*.txt` estão no `.gitignore`.
- Primeira conta de administrador (a senha é pedida sem aparecer na tela): `python -m app.create_admin email@cafe.pt`.

## 4. Estrutura e arquivos-chave

```
backend/app/config.py       # lê o .env (python-dotenv): DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, CORS_ORIGINS
backend/app/db.py           # get_connection, get_db e o apelido DbConn
backend/app/main.py         # junta os routers e as rotas de saúde
backend/app/security.py     # hash de senha (Argon2id), token opaco, hash SHA-256 de token
backend/app/auth.py         # login, logout, /auth/me, troca de senha, dependências de acesso
backend/app/login_guard.py  # bloqueio de login por tentativas e limpeza de registos velhos
backend/app/users.py        # contas (criar, listar, desativar, redefinir senha)
backend/app/create_admin.py # script para criar o primeiro administrador
backend/app/device.py       # tablet da mesa: token, pedidos, conta, chamada
backend/app/events.py       # eventos (lista pública e gestão do administrador)
backend/app/expenses.py     # despesas (só administrador: criar, listar, ver, editar, apagar)
backend/app/finance.py      # faturação por dia, margem bruta e resumo do período (lê as views)
backend/app/ingredients.py  # ingredientes
backend/app/stock.py        # entradas de estoque
backend/app/menu_items.py   # itens do cardápio e receitas
backend/app/categories.py   # categorias do cardápio (criar, listar, editar, apagar com realocação)
backend/app/production.py   # produção em lote
backend/app/orders.py       # pedidos (criar, listar, avançar estado, pagar, cancelar)
backend/app/tables.py       # mesas
backend/app/waiter_calls.py # chamadas ao empregado
backend/app/allergens.py    # alérgenos (lista dos 14 e definição por item)
backend/app/public_menu.py  # cardápio público (sem receita, custo nem estoque)
backend/tests/conftest.py   # fixtures (ver seção 8)
backend/tests/test_access_matrix.py  # toda rota precisa estar classificada (ver seção 7)
database/schema.sql         # esquema completo (fonte da verdade do banco)
database/migrations/        # alterações numeradas para bases JÁ existentes (001 a 004...)
database/tests/schema_tests.sql      # testes do esquema, dentro de BEGIN ... ROLLBACK
frontend/src/App.tsx        # carrega o cardápio, guarda o idioma e junta os componentes
frontend/src/api.ts         # tipos e chamadas à API (toda chamada passa por aqui)
frontend/src/idioma.ts      # textos nos três idiomas, contexto e useIdioma()
frontend/src/formatar.ts    # preços, datas e dias da semana por idioma
frontend/src/filtrar.ts     # regras de categoria e busca, separadas da tela
frontend/src/componentes/   # um componente por arquivo, com o seu .module.css
frontend/public/fotos/      # fotos do café: FORA do Git até a dona autorizar
```

## 5. O que já está feito

**58 rotas**, todas classificadas na matriz de acesso (`public` 7, `auth` 3, `staff` 10, `admin` 34, `device` 4):

- **Públicas:** `GET /`, `/health`, `/health/db`; cardápio (`GET /public/menu`); alérgenos (`GET /allergens`); eventos (`GET /public/events?range=week|month`); `POST /auth/login`.
- **Qualquer conta:** `POST /auth/logout`, `GET /auth/me`, `POST /auth/change-password`.
- **Balcão (`staff` ou `admin`):** pedidos (`POST/GET /orders`, `GET /orders/{id}`, `PATCH /orders/{id}/status`, `POST /orders/{id}/pay`, `POST /orders/{id}/cancel`), mesas (`GET /tables`), chamadas (`POST /tables/{n}/calls`, `GET /calls`, `POST /calls/{id}/attend`).
- **Administrador:** ingredientes e entradas, itens do cardápio, receitas, produção em lote, alérgenos por item, categorias (`POST/GET /categories`, `PUT/DELETE /categories/{id}`, `PUT /menu-items/{id}/category`), mesas (`POST /tables`), token do tablet (`POST/DELETE /tables/{n}/device-token`), eventos (`GET/POST /events`, `PUT/DELETE /events/{id}`), contas (`GET/POST /users`, `POST /users/{id}/deactivate`, `POST /users/{id}/reset-password`), despesas (`POST/GET /expenses`, `GET/PUT/DELETE /expenses/{id}`) e finanças (`GET /finance/daily-revenue`, `/finance/margins`, `/finance/summary`).
- **Tablet da mesa (cabeçalho `X-Device-Token`):** `POST/GET /device/orders`, `GET /device/bill`, `POST /device/calls`.

O banco tem as views `low_stock_ingredient`, `v_order_total`, `daily_revenue`, `menu_item_margin` e `menu_item_recipe_status`. A tabela `expense` guarda quem registou cada despesa (`created_by`).

**Frontend:** cardápio do tablet só de leitura (cartões, categorias, busca, carrossel de eventos, PT/EN/ES). Não usa ainda o token do tablet nem faz pedidos. Sem testes automáticos: confere-se com `npm run lint`, `npm run build` e no navegador.

Testes: **573 de API** (pytest) e **19 de esquema** (SQL, T1 a T19).

## 6. Regras de domínio (não quebre)

- `menu_item.stock_mode`: `none` (nada controlado), `on_demand` (feito na hora: a venda desconta os ingredientes da receita) e `batch` (feito em lote: a **produção** desconta os ingredientes e soma `stock_quantity`, e a **venda** desconta unidades prontas).
- **Item incompleto = controla estoque (`on_demand` ou `batch`) e não tem nenhuma linha de receita.** Itens `none` nunca precisam de receita. Essa regra tem **uma única definição**: a view `menu_item_recipe_status` (`missing_recipe`). **Não a reescreva em Python:** leia a view. Efeitos: o cardápio público **esconde** o item; o painel do administrador continua a vê-lo e mostra `missing_recipe`; **criar pedido com ele é recusado (409)**, no balcão e no tablet (o tablet vê sempre a mensagem genérica "Item indisponível no momento").
- **Saldos só mudam por movimentos.** `ingredient.stock` e `menu_item.stock_quantity` nunca são editados à mão. A API **insere** linhas em `stock_movement` (ingredientes) e `item_stock_movement` (unidades prontas), e **triggers do banco** atualizam os saldos.
- **Cada movimento guarda quem o fez (`created_by`):** venda no balcão, cancelamento (ajuste e desperdício), entrada de estoque e produção. Movimentos de pedidos do **tablet ficam sem autor** (`NULL`), porque a mesa não tem conta.
- Os movimentos são **só de acrescentar** (um trigger proíbe `UPDATE`/`DELETE`). Correção = novo movimento de tipo `ajuste`. Por isso as chaves estrangeiras vindas dos movimentos **impedem apagar** o item, o ingrediente ou o usuário referenciado: eles devem ser **arquivados** (`active = FALSE`), não apagados. (Ainda não há rotas de arquivar item ou ingrediente; é uma pendência. Confirmado em experiência: depois de uma venda, nem o pedido, nem o item, nem o ingrediente podem ser apagados; só arquivados por `UPDATE ... SET active = FALSE`.)
- Sinais: `entrada` positiva; `saida`, `producao`, `venda`, `desperdicio` negativos; `ajuste` com qualquer sinal (≠ 0). `item_stock_movement` não tem `saida`.
- **O estoque pode ficar negativo** (decisão tomada): o café não deve recusar o registro de algo que já aconteceu; o saldo negativo aparece na view `low_stock_ingredient`. A venda de um item em lote **não confere** se há unidades prontas (decisão ainda em aberto).
- **Finanças (decisões do dono):** tudo só do **administrador** (o balcão recebe 403); despesas podem ser **editadas e apagadas** (o autor, `created_by`, não muda ao editar); a margem é **bruta** (o preço já inclui IVA; a taxa fica para combinar com um contabilista); o custo do ingrediente é o **último preço pago** (`unit_cost` de cada entrada de estoque atualiza `ingredient.cost_per_unit`; entrada sem preço não mexe nele); o custo da receita é copiado para `order_item.unit_cost` no momento da venda. A faturação só conta pedidos **pagos**, no dia de **Lisboa** (a view `daily_revenue`). Períodos: `start` e `end` obrigatórios, no máximo 366 dias, `start` depois de `end` dá 422. **Leia as views; não recalcule faturação nem margem em Python.**
- **Dinheiro e quantidades em `NUMERIC`/`Decimal`, nunca `float`.** Na API as quantidades saem como texto (`"2500.500"`).
- **Categorias (decisões do dono):** só o administrador as gere; categoria com itens ativos não se apaga sem `move_to` (409), que move **todos** os itens, arquivados incluídos; o nome não se repete (sem diferenciar maiúsculas; regra na API, não no banco). Item sem categoria continua à venda e aparece em "Tudo" e em "Outros"; categoria sem itens não mostra botão.
- `ingredient.name` é único **sem diferenciar maiúsculas** (índice em `lower(name)`) e a API corta espaços nas pontas.
- O total do pedido **não é guardado**: vem da view `v_order_total`. Preço, nome e custo são **copiados para `order_item` no momento do pedido** (nunca confie em preço vindo do cliente).
- Estados do pedido só avançam: `pending < preparing < ready < delivered < paid`; pode saltar etapas, não voltar; `cancelled` vale a partir de qualquer estado menos `paid`; `paid` e `cancelled` são finais (um trigger impõe isso).
- Idiomas: colunas `_pt`, `_en`, `_es`; só o português é obrigatório.
- O esquema inclui os 14 alérgenos da UE (tabelas `allergen` e `menu_item_allergen`).
- Este sistema **não substitui** programa de faturação certificado (AT, em Portugal); o IVA deve ser tratado com um contabilista.
- **Pedidos:** o estoque é descontado **na criação** do pedido (`stock_deducted`). Item `on_demand` desconta os ingredientes da receita; item `batch` desconta unidades prontas; item `none` não desconta nada. Item indisponível também é recusado (409).
- **Pagamento:** só quem não está pago nem cancelado pode ser pago (um único `UPDATE` condicional). Pagar duas vezes é 409.
- **Cancelamento:** pedido pago não cancela (409); cancelar duas vezes é 409 e não devolve estoque duas vezes. **DECISÃO DO USUÁRIO:** cancelar **antes do preparo** (`pending`) devolve o estoque e qualquer conta de balcão pode fazê-lo; cancelar **depois de feito** (`preparing`, `ready` ou `delivered`) **não devolve**: o consumo vira **desperdício** (um movimento `ajuste` que reverte a venda, seguido de um `desperdicio` com a mesma quantidade) e **só o administrador** pode fazê-lo.
- **Chamadas ao empregado:** uma única chamada pendente por mesa e por tipo (índice parcial único `waiter_call_one_pending_key`); atendida a chamada, uma nova pode ser aberta.
- **Tablet:** no máximo **5 pedidos `pending` por mesa** ao mesmo tempo (`429` ao passar; o balcão não tem esse limite). O "valor a pagar" (`GET /device/bill`) soma os pedidos da própria mesa que não estão pagos nem cancelados, incluindo os já entregues. O tablet **não consegue consultar pedidos de outra mesa** (não existe rota com id de pedido).
- **Eventos:** a lista pública mostra só os publicados, `week` = de hoje a hoje+6 dias, `month` = de hoje a hoje+29 dias, com "hoje" no fuso de **Lisboa**, ordenados por data, hora (sem hora por último) e id. Só o administrador cria, edita e apaga.

## 7. Segurança e acesso (decisões do usuário)

- **Contas:** tabela `app_user`, papéis `admin` e `staff` **separados** (o `staff` é o balcão/garçons; uma conta compartilhada do balcão é aceitável). E-mail único sem diferenciar maiúsculas. **Senha de 12 a 128 caracteres** para todos, sem regras de símbolos (comprimento vale mais). Hash **Argon2id** (`pwdlib`).
- **Sessão:** token opaco (`secrets.token_urlsafe(32)`) devolvido **uma vez** no login; o banco guarda só o **hash SHA-256** em `auth_session`; validade de **12 horas**; desativar uma conta apaga as sessões dela. Cabeçalho `Authorization: Bearer <token>`. Sessões vencidas são apagadas a cada login.
- **Mensagem genérica no login:** "E-mail ou senha inválidos" para e-mail inexistente, senha errada ou conta inativa; o login verifica um hash falso quando o e-mail não existe, para o tempo de resposta não revelar contas.
- **Bloqueio de login:** **5 senhas erradas seguidas para o mesmo e-mail bloqueiam por 10 minutos** (`429` com `Retry-After`). Vale também para e-mails que não existem (não revela contas). O bloqueio é por e-mail, **não por IP** (o café usa um só Wi-Fi). A senha certa também é recusada durante o bloqueio. A 5ª falha ainda responde 401; a 6ª tentativa, 429. Um acerto zera a contagem. A senha atual errada em `POST /auth/change-password` conta como falha.
- **Troca de senha:** a própria conta troca com a senha atual (as outras sessões dela caem; a atual continua). O administrador redefine a senha de **outra** conta (todas as sessões dela caem e o bloqueio é limpo); não pode redefinir a própria por essa rota.
- **Papéis:** o administrador não pode desativar a si mesmo. O `staff` não acessa nada de administração.
- **Tablet:** cabeçalho `X-Device-Token`; o administrador gera o token (`POST /tables/{n}/device-token`), ele é mostrado **uma vez** e o banco guarda só o hash em `cafe_table.device_token_hash`. Login de equipa não abre rotas `/device/*`, e token de tablet não abre nenhuma rota da equipa.
- **CORS:** lista fechada em `CORS_ORIGINS` (por omissão, só `localhost:5173` e `127.0.0.1:5173`); nunca `*`. Um erro 500 sai sem o cabeçalho de CORS e **parece** erro de CORS no navegador: veja primeiro o terminal do uvicorn.
- **A matriz de acesso:** `backend/tests/test_access_matrix.py` lista **toda** rota com o seu nível (`public`, `auth`, `staff`, `admin`, `device`) e **falha** se uma rota nova não for classificada ou se uma listada deixar de existir. Ao criar uma rota, classifique-a ali no mesmo commit.
- **Ainda não feito (antes de ligar de verdade):** HTTPS, endereço real em `CORS_ORIGINS`, backup, desligar `/docs`, segredos fora do código. **Não exponha o servidor à internet antes disso.**

## 8. Padrões de código

- SQL escrito à mão com `psycopg`, **sempre com `%s` e parâmetros separados**. Nunca monte SQL com texto vindo de fora. (Constantes do próprio código, como a lista de colunas, podem ir em f-string.)
- As rotas recebem a conexão por `conn: DbConn`. O `DbConn` usa `scope="function"` para que o **commit aconteça antes de a resposta ser enviada**. Sem isso, no FastAPI atual o código depois do `yield` roda **depois** da resposta.
- **ARMADILHA DO `get_db`:** ele faz **commit** se a rota **retorna**, mas faz **ROLLBACK se a rota levanta qualquer exceção** (inclusive `HTTPException`). Portanto, quando uma falha **precisa ficar gravada** (o contador de tentativas de login, a senha atual errada), a rota deve **retornar um `JSONResponse`** com o status de erro, e **não** levantar `HTTPException`. Erros que não gravam nada (409, 404, 422) continuam a levantar `HTTPException`. Já testamos isso com um experimento.
- Códigos de resposta: `201` ao criar, `200` ao consultar ou substituir (`PUT`), `204` sem corpo, `401` não autenticado (com `WWW-Authenticate: Bearer`), `403` papel insuficiente, `404` o recurso não existe, `409` conflito com o estado atual, `422` dados que não fazem sentido, `429` limite ou bloqueio.
- **Fixtures dos testes (`conftest.py`):** `conn` (conexão do teste, com `ROLLBACK` no fim); `api` (cliente já logado como **admin** de mentira, com a mesma conexão; para os testes que não tratam de login); `anon_api` (cliente **sem** login falso: testa o caminho real de autenticação; não use `api` e `anon_api` no mesmo teste); `make_user`; `login_as(role)` (cria a conta, faz login de verdade e devolve os headers); `make_device(number=None, active=True)` (cria a mesa com token e devolve `(número, headers)`). Todos os testes usam `cafe_test` (o `conftest.py` força isso).
- **Testes do "caminho real":** a conexão dos testes nunca faz rollback no meio, então testes comuns **não enxergam** a armadilha do `get_db`. Para funcionalidades que dependem de gravar uma falha, existem testes **sem troca de dependência** (`TestClient(app)` com `app.dependency_overrides.clear()`), com limpeza própria num `finally`.
- Depois de um erro tratado do banco (por exemplo `UniqueViolation` virando 409), a transação do teste fica abortada: **não rode mais comandos no mesmo teste**.
- Funções auxiliares dos testes não começam com `test_`.
- **Todo teste de 404 confere também o campo `detail`**, porque rota inexistente também devolve 404 (falso verde).
- Apelidos de tipo com `TypeAlias` explícito (o Pylance reclamava de `DbConn` sem isso).
- Imports: bibliotecas padrão, depois terceiros, depois `app.*`, cada grupo em ordem alfabética; **sem imports duplicados nem sobrando** (o `pyflakes` não está no `requirements.txt`; use-o fora do projeto se quiser).

### Frontend

- Nomes em português; um componente por arquivo, com CSS Modules; cores e fontes só pelas variáveis de `index.css`.
- Todo texto visível vai em `idioma.ts`, nos três idiomas. Nomes vindos da API passam por `nomeNoIdioma` (sem tradução, usa o português).
- Dinheiro chega como texto; `Number()` só para mostrar. **Contas ficam no backend.**
- Datas: `new Date("2026-12-27")` é meia-noite UTC; formate com `timeZone: 'UTC'`, senão aparece o dia anterior no Brasil. A hora do evento é mostrada como foi escrita (hora de Portugal).
- Áreas de toque com pelo menos 48 px. Fotos dentro de uma moldura com `position: relative` e a imagem em `position: absolute`, senão uma foto quadrada estica o cartão.
- Não ponha na tela botões que ainda não fazem nada.
- O desenho de cada tela é mostrado ao usuário e aprovado antes de ser programado.

## 9. Armadilhas já encontradas

- **Nunca chame `conn.commit()` nem `conn.transaction()` dentro de uma rota.** O `transaction()` mais externo faz commit e **quebraria o isolamento dos testes**. Quem faz commit é o `get_db`.
- **Mudou o `schema.sql`?** Crie também uma **migração numerada** em `database/migrations/` (cada uma roda **uma vez** em cada base existente; uma segunda execução dá "already exists", e isso é esperado, não "consertar"). **Nunca rode o `schema.sql` inteiro numa base que já existe.** Valide o `schema.sql` numa base descartável (índices só podem vir depois da tabela que indexam) e a migração numa base descartável criada com o esquema anterior.
- Dados de `cafe_dev` com movimentos **não podem ser apagados** (por desenho). Itens e ingredientes de teste sem movimentos podem ser apagados com `DELETE` direto, na ordem certa (primeiro o item, que leva a receita junto; depois o ingrediente).
- `.fetchone()` pode devolver `None`.
- Nos testes de saldo, cuidado para não confundir **o que foi consumido** com **o que sobrou**.
- Falhas de conexão com o banco nos testes costumam ser: serviço do PostgreSQL desligado ou `.env` errado.
- VS Code em "Modo Restrito" ou aberto como administrador causa avisos falsos do Pylance; a pasta deve ser confiável e o editor aberto num PowerShell normal. O PowerShell de administrador começa em `C:\Windows\System32`, então um comando rodado sem `cd` antes cria arquivos lá.
- **Ordem de travas (deadlock):** pedidos que mexem nas mesmas linhas devem travá-las **sempre na mesma ordem**: itens do cardápio em ordem crescente de id, depois ingredientes em ordem crescente de id (o cancelamento segue a mesma ordem).
- **Mudança de estado: use `UPDATE ... WHERE status NOT IN (...)` condicional**, e não "ler e depois gravar".
- **Limites que contam linhas (como os 5 pedidos pendentes por mesa):** trave a linha da mesa (`SELECT ... FOR UPDATE`) antes de contar, para dois toques simultâneos não furarem o limite.
- **Capture só o erro esperado** (`psycopg.errors.RaiseException` para o trigger de transições); `psycopg.Error` esconderia falhas reais do banco.
- `now()` é o mesmo para todas as linhas de uma transação: listas ordenadas por data precisam de desempate por `id`.
- **Pydantic:** modelos não aceitam argumentos posicionais (monte-os por palavra-chave).
- **Testes que conferem o nome da base** (`test_banco_de_testes.py`) falham se alguém trocar `cafe_test` por outra base, por exemplo para validar numa base descartável; isso é esperado.
- **Sessões e senhas em capturas de tela:** tokens e senhas apareceram em *screenshots*; cubra com caixas pretas preenchidas.

## 10. Próximos passos

Sugestões de desenho (o usuário decide). Ordem acordada:

1. ~~Endurecimento do login e do tablet~~ (feito).
2. ~~Itens sem receita escondidos do cliente e registro de quem fez cada movimento~~ (feito).
3. ~~Atualizar `AGENTS.md` e `README.md`~~ (feito; atualizados de novo após o financeiro).
4. ~~Financeiro (despesas, faturação por dia, margem bruta e resumo)~~ (feito).
5. **Telas em TypeScript**, nesta ordem: ~~cardápio do tablet~~ (feito); detalhe do item, pedido, conta e chamada (primeiro o desenho); balcão; administrador.
6. **Preparar a nuvem (UE):** HTTPS, endereço real em `CORS_ORIGINS`, backup, desligar `/docs`, segredos fora do código. O usuário ainda vai pesquisar preços.
7. Depois: dados fictícios com análises (é um projeto de Ciências de Dados), testes ponta a ponta com Playwright, paginação de `GET /orders` (hoje sem limite e com três consultas por pedido), teste do caminho real de `get_db` para mais rotas.

Pendências pequenas: rotas para **editar** item do cardápio (nome, preço, descrição, foto) e para **arquivar** item e ingrediente, necessárias antes do painel do administrador; a foto do item (`image_url`) hoje só se muda por SQL; decidir se a venda em lote recusa quando não há unidades prontas; tirar o import sobrando de `events.py` (`pydantic.Field`); apagar a pasta antiga `C:\Windows\System32\cafe-system` (pelo Explorador de Arquivos); abrir o PowerShell e o VS Code sem permissão de administrador. O arquivo `docs/aprendizados.md` (uma frase do usuário por sessão) **ainda não existe**; crie-o só se o usuário pedir.

## 11. Trabalho com mais de uma IA

O usuário usa mais de um assistente, com papéis diferentes:

- **Claude (em conversa com o usuário):** arquiteto, professor e revisor. **Sugere** o desenho (quem decide é o usuário), escreve a especificação e os **testes de contrato**, valida com uma solução de referência própria, monta "pacotes" e revisa os diffs antes de liberar o commit.
- **Outras ferramentas (agentes de terminal ou chats):** **executoras**. Implementam tarefas pequenas e já especificadas, a partir do pacote: `contrato/` (testes e SQL), `TAREFA_*.md` e `LEIA-ME.md`. A pasta `referencia_NAO_ENVIAR/` é a solução do Claude e **nunca** é mostrada aos executores. Tarefas de **banco** (SQL, migrações) e de **API** (Python) são entregues separadamente, nessa ordem.

**Se você é executor:**

1. Os testes que o usuário trouxer são o **contrato**. **Não os altere** nem enfraqueça um `assert`. Se achar que um teste está errado, diga e explique, sem editá-lo.
2. Faça o **mínimo** para os testes passarem. Não refatore nem acrescente funcionalidades fora da tarefa. **Não troque o espaçamento nem reformate linhas que não precisa tocar.**
3. Não mude o esquema do banco sem avisar. Se mudar, atualize `database/schema.sql`, crie a migração numerada e liste os comandos para as bases existentes (`cafe_dev` e `cafe_test`). **Aplique cada migração só uma vez.** Se aparecer "already exists", **pare e relate**, não "conserve" a migração.
4. **Não faça commit nem push.** O usuário revisa o `git diff`, o Claude dá o "liberado" e só então o usuário faz o commit.
5. Rode só contra a `cafe_test`. Não mexa em `.env`, `requirements.txt` nem em ficheiros fora da tarefa.
6. Sem imports duplicados ou sobrando nos ficheiros que tocar.
7. Ao terminar, entregue o relatório abaixo, completo, para o usuário levar ao Claude.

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

**Fluxo de uma fatia (para o Claude e o usuário):** pacote → Grok (banco) → o usuário confere os hashes SHA-256 dos ficheiros do banco com `Get-FileHash` → commit do banco → Muse (API) → relatório, `git status` e `git diff --cached` ao Claude → **"liberado"** do Claude → commit e push.

**Se você é o Claude:** numa conversa nova você pode não ter o histórico anterior. Trabalhe a partir deste arquivo, do relatório, do `git log --oneline -5`, do resultado do `pytest` e do `git diff` que o usuário trouxer. Ao revisar, transforme cada achado em um **teste que falha**, para prová-lo, e confirme os números no computador do usuário (não só no relatório do executor).
