-- =====================================================================
-- Cafe System - esquema do banco v2 (PostgreSQL 16)
-- Base: entidades do protótipo CaféGest (Base44), normalizadas e reforçadas.
--
-- Convenções
--   * Dinheiro em euros, sempre NUMERIC (nunca float).
--   * Datas/horas em TIMESTAMPTZ (guardadas em UTC). O "hoje" do café é
--     sempre calculado no fuso Europe/Lisbon (ver view daily_revenue).
--   * Nada de apagar histórico: itens, ingredientes e utilizadores são
--     arquivados (active = FALSE) em vez de removidos.
--
-- Regras de estoque (as duas formas de item do café)
--   stock_mode = 'none'      -> nada é controlado (ex.: copo de vinho)
--   stock_mode = 'on_demand' -> feito na hora (ex.: galão). Ao fazer o
--                               pedido, os ingredientes da receita são
--                               descontados (stock_movement tipo 'venda').
--   stock_mode = 'batch'     -> feito em lote (ex.: biscoitos). Ao registar
--                               a produção, os ingredientes são descontados
--                               (stock_movement 'producao') e o item ganha
--                               unidades prontas (item_stock_movement
--                               'producao'). Cada venda desconta unidades
--                               prontas (item_stock_movement 'venda').
--
-- O saldo (ingredient.stock / menu_item.stock_quantity) NUNCA é editado à
-- mão: só muda através de linhas inseridas nas tabelas de movimentos, e os
-- triggers abaixo aplicam a conta. Assim o saldo e o histórico não divergem.
-- Estoque pode ficar negativo (contagem errada): o café não deve recusar um
-- pedido por isso. O valor negativo aparece na view low_stock_ingredient.
-- =====================================================================

-- ---------------------------------------------------------------
-- Funções genéricas
-- ---------------------------------------------------------------
CREATE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Tabelas de movimentos são só de acrescentar: correções são novos
-- movimentos do tipo 'ajuste', nunca edições.
CREATE FUNCTION forbid_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'A tabela % é só de acrescentar: use um movimento de ajuste.', TG_TABLE_NAME;
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------
-- Utilizadores (admin = dono, staff = funcionários)
-- ---------------------------------------------------------------
CREATE TABLE app_user (
    id            SERIAL PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('admin', 'staff')),
    active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    name          TEXT CHECK (btrim(name) <> '')   -- vazio nas contas antigas: mostra-se o e-mail
);

-- O e-mail é único sem diferenciar maiúsculas (Ana@cafe.pt = ana@cafe.pt).
CREATE UNIQUE INDEX app_user_email_lower_key ON app_user (lower(email));

-- Sessões de login (token opaco). Guarda o HASH do token, nunca o token:
-- quem roubar a base não consegue usar as sessões. Logout = apagar a linha.
CREATE TABLE auth_session (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at  TIMESTAMPTZ NOT NULL,
    CHECK (expires_at > created_at)
);
CREATE INDEX auth_session_user_idx ON auth_session (user_id);
CREATE INDEX auth_session_expires_idx ON auth_session (expires_at);

-- Tentativas de login falhadas, POR E-MAIL (exista a conta ou não), para bloquear
-- quem tenta adivinhar senhas sem revelar quais e-mails existem.
CREATE TABLE login_attempt (
    email           TEXT PRIMARY KEY CHECK (email = lower(email)),
    failures        INTEGER NOT NULL DEFAULT 0 CHECK (failures >= 0),
    locked_until    TIMESTAMPTZ,
    last_failed_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX login_attempt_last_failed_idx ON login_attempt (last_failed_at);

-- ---------------------------------------------------------------
-- Cardápio
-- Idiomas: pt-PT obrigatório; en-GB e es-ES opcionais (a aplicação usa
-- o português quando faltar a tradução).
-- ---------------------------------------------------------------
CREATE TABLE category (
    id         SERIAL PRIMARY KEY,
    name_pt    TEXT NOT NULL,
    name_en    TEXT,
    name_es    TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    auto_translated TEXT[] NOT NULL DEFAULT '{}'   -- textos traduzidos pela máquina: {name_en,...}
);

-- Os 14 alérgenos de declaração obrigatória na UE (Reg. 1169/2011).
CREATE TABLE allergen (
    code    TEXT PRIMARY KEY,
    name_pt TEXT NOT NULL,
    name_en TEXT NOT NULL,
    name_es TEXT NOT NULL
);

INSERT INTO allergen (code, name_pt, name_en, name_es) VALUES
    ('gluten',      'Cereais com glúten',              'Cereals containing gluten',      'Cereales con gluten'),
    ('crustaceans', 'Crustáceos',                      'Crustaceans',                    'Crustáceos'),
    ('eggs',        'Ovos',                            'Eggs',                           'Huevos'),
    ('fish',        'Peixe',                           'Fish',                           'Pescado'),
    ('peanuts',     'Amendoins',                       'Peanuts',                        'Cacahuetes'),
    ('soy',         'Soja',                            'Soya',                           'Soja'),
    ('milk',        'Leite',                           'Milk',                           'Leche'),
    ('nuts',        'Frutos de casca rija',            'Tree nuts',                      'Frutos de cáscara'),
    ('celery',      'Aipo',                            'Celery',                         'Apio'),
    ('mustard',     'Mostarda',                        'Mustard',                        'Mostaza'),
    ('sesame',      'Sésamo',                          'Sesame',                         'Sésamo'),
    ('sulphites',   'Dióxido de enxofre e sulfitos',   'Sulphur dioxide and sulphites',  'Dióxido de azufre y sulfitos'),
    ('lupin',       'Tremoço',                         'Lupin',                          'Altramuces'),
    ('molluscs',    'Moluscos',                        'Molluscs',                       'Moluscos');

CREATE TABLE menu_item (
    id             SERIAL PRIMARY KEY,
    category_id    INTEGER REFERENCES category(id) ON DELETE SET NULL,
    name_pt        TEXT NOT NULL,
    name_en        TEXT,
    name_es        TEXT,
    description_pt TEXT,
    description_en TEXT,
    description_es TEXT,
    price          NUMERIC(8,2) NOT NULL CHECK (price >= 0),  -- euros, preço ao cliente
    image_url      TEXT,
    available      BOOLEAN NOT NULL DEFAULT TRUE,   -- aparece no cardápio dos tablets
    active         BOOLEAN NOT NULL DEFAULT TRUE,   -- FALSE = arquivado (some do painel)
    stock_mode     TEXT NOT NULL DEFAULT 'none'
                   CHECK (stock_mode IN ('none', 'on_demand', 'batch')),
    stock_quantity INTEGER NOT NULL DEFAULT 0,      -- unidades prontas; só em 'batch'
    recipe_yield   INTEGER NOT NULL DEFAULT 1       -- "esta receita dá para N": só para a mostrar
                   CHECK (recipe_yield BETWEEN 1 AND 1000),
    allergen_free  BOOLEAN NOT NULL DEFAULT FALSE,  -- alguém CONFIRMOU que não tem nenhum dos 14
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    auto_translated TEXT[] NOT NULL DEFAULT '{}',
    CONSTRAINT stock_quantity_only_for_batch
        CHECK (stock_mode = 'batch' OR stock_quantity = 0)
);

CREATE TRIGGER trg_menu_item_updated BEFORE UPDATE ON menu_item
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------
-- Fotos do cardápio e dos eventos
-- O id é o SHA-256 do conteúdo: a mesma foto nunca é guardada duas vezes, e o
-- endereço muda sempre que a foto muda (o navegador pode guardá-la para sempre).
-- menu_item.image_url e event.image_url guardam '/photos/<id>.webp'.
-- ---------------------------------------------------------------
CREATE TABLE photo (
    id         TEXT PRIMARY KEY CHECK (id ~ '^[0-9a-f]{64}$'),
    content    BYTEA NOT NULL CHECK (octet_length(content) BETWEEN 1 AND 2000000),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE menu_item_allergen (
    menu_item_id  INTEGER NOT NULL REFERENCES menu_item(id) ON DELETE CASCADE,
    allergen_code TEXT    NOT NULL REFERENCES allergen(code),
    PRIMARY KEY (menu_item_id, allergen_code)
);

-- ---------------------------------------------------------------
-- Ingredientes
-- ---------------------------------------------------------------
CREATE TABLE ingredient (
    id            SERIAL PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    unit          TEXT NOT NULL DEFAULT 'g' CHECK (unit IN ('g', 'ml', 'un')),
    stock         NUMERIC(12,3) NOT NULL DEFAULT 0,  -- saldo: só muda via stock_movement
    min_stock     NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (min_stock >= 0),
    cost_per_unit NUMERIC(12,6) NOT NULL DEFAULT 0 CHECK (cost_per_unit >= 0),  -- euros por g/ml/un (6 casas: 0,85 €/L são 0,00085 €/ml)
    supplier      TEXT,
    active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_ingredient_updated BEFORE UPDATE ON ingredient
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Nomes de ingredientes não se repetem, ignorando maiúsculas e minúsculas
-- (Farinha, farinha e FARINHA são o mesmo ingrediente).
CREATE UNIQUE INDEX ingredient_name_lower_key ON ingredient (lower(name));

-- Receita (ficha técnica): quanto de cada ingrediente vai em UMA unidade
-- do item, na unidade do ingrediente.
CREATE TABLE recipe_item (
    menu_item_id  INTEGER NOT NULL REFERENCES menu_item(id) ON DELETE CASCADE,
    ingredient_id INTEGER NOT NULL REFERENCES ingredient(id) ON DELETE RESTRICT,
    quantity      NUMERIC(14,6) NOT NULL CHECK (quantity > 0),  -- por UNIDADE (6 casas: 500 g / 12)
    PRIMARY KEY (menu_item_id, ingredient_id)
);

-- ---------------------------------------------------------------
-- Mesas (cada tablet fica ligado a uma mesa)
-- device_token_hash guarda o HASH do token do tablet, nunca o token.
-- ---------------------------------------------------------------
CREATE TABLE cafe_table (
    number            INTEGER PRIMARY KEY CHECK (number > 0),
    device_token_hash TEXT UNIQUE,
    active            BOOLEAN NOT NULL DEFAULT TRUE
);

-- ---------------------------------------------------------------
-- Pedidos
-- O total não é guardado: calcula-se a partir dos itens (view v_order_total),
-- para nunca ficar diferente da soma das linhas.
-- ---------------------------------------------------------------
CREATE TABLE customer_order (
    id             SERIAL PRIMARY KEY,
    order_number   TEXT NOT NULL UNIQUE,
    table_number   INTEGER NOT NULL REFERENCES cafe_table(number),
    status         TEXT NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending','preparing','ready','delivered','paid','cancelled')),
    payment_method TEXT CHECK (payment_method IN ('cash','card','mbway')),
    notes          TEXT,
    stock_deducted BOOLEAN NOT NULL DEFAULT FALSE,  -- evita descontar o estoque duas vezes
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    paid_at        TIMESTAMPTZ,
    client_key     UUID,                            -- código do envio do tablet (evita pedidos em dobro)
    CONSTRAINT paid_needs_method_and_date
        CHECK ((status = 'paid') = (paid_at IS NOT NULL)
               AND (status <> 'paid' OR payment_method IS NOT NULL))
);

-- O mesmo código não pode criar dois pedidos na mesma mesa.
CREATE UNIQUE INDEX customer_order_client_key
    ON customer_order (table_number, client_key) WHERE client_key IS NOT NULL;

CREATE TRIGGER trg_order_updated BEFORE UPDATE ON customer_order
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Estados só avançam (pending < preparing < ready < delivered < paid).
-- Pode-se saltar etapas (ex.: bebida servida na hora), mas não voltar atrás.
-- 'cancelled' vale a partir de qualquer estado, menos de 'paid'.
-- 'paid' e 'cancelled' são finais.
CREATE FUNCTION check_order_transition() RETURNS trigger AS $$
DECLARE
    old_rank INTEGER;
    new_rank INTEGER;
BEGIN
    IF NEW.status = OLD.status THEN
        RETURN NEW;
    END IF;
    IF OLD.status IN ('paid', 'cancelled') THEN
        RAISE EXCEPTION 'Pedido % já está %: o estado não pode mudar.', OLD.id, OLD.status;
    END IF;
    IF NEW.status = 'cancelled' THEN
        RETURN NEW;
    END IF;
    old_rank := array_position(ARRAY['pending','preparing','ready','delivered','paid'], OLD.status);
    new_rank := array_position(ARRAY['pending','preparing','ready','delivered','paid'], NEW.status);
    IF new_rank <= old_rank THEN
        RAISE EXCEPTION 'Transição inválida de % para %.', OLD.status, NEW.status;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_order_transition BEFORE UPDATE OF status ON customer_order
    FOR EACH ROW EXECUTE FUNCTION check_order_transition();

CREATE TABLE order_item (
    id           SERIAL PRIMARY KEY,
    order_id     INTEGER NOT NULL REFERENCES customer_order(id) ON DELETE CASCADE,
    menu_item_id INTEGER REFERENCES menu_item(id) ON DELETE SET NULL,
    name         TEXT NOT NULL,                                -- nome no momento do pedido
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    unit_price   NUMERIC(8,2) NOT NULL CHECK (unit_price >= 0),  -- preço no momento do pedido
    unit_cost    NUMERIC(10,4) CHECK (unit_cost >= 0),         -- custo da receita no momento (margem real)
    notes        TEXT
);

-- Histórico de estados: permite medir tempos (pedido -> pronto -> entregue).
CREATE TABLE order_status_history (
    id         SERIAL PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES customer_order(id) ON DELETE CASCADE,
    status     TEXT NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE FUNCTION log_order_status() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'INSERT' OR NEW.status IS DISTINCT FROM OLD.status THEN
        INSERT INTO order_status_history (order_id, status) VALUES (NEW.id, NEW.status);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_order_status_log AFTER INSERT OR UPDATE OF status ON customer_order
    FOR EACH ROW EXECUTE FUNCTION log_order_status();

-- ---------------------------------------------------------------
-- Movimentos de estoque de INGREDIENTES
-- quantity: positiva = entra, negativa = sai.
--   entrada     compra/reposição (>0), com unit_cost opcional (preço pago)
--   saida       retirada manual (<0)
--   producao    ingredientes gastos num lote (<0)
--   venda       ingredientes gastos num item feito na hora (<0)
--   desperdicio perda/estrago (<0)
--   ajuste      correção de contagem, inclusive devolver ao cancelar
--               um pedido (qualquer sinal)
-- ---------------------------------------------------------------
CREATE TABLE stock_movement (
    id            SERIAL PRIMARY KEY,
    ingredient_id INTEGER NOT NULL REFERENCES ingredient(id),
    type          TEXT NOT NULL
                  CHECK (type IN ('entrada','saida','producao','venda','desperdicio','ajuste')),
    quantity      NUMERIC(12,3) NOT NULL,
    unit_cost     NUMERIC(12,6) CHECK (unit_cost >= 0),
    note          TEXT,
    menu_item_id  INTEGER REFERENCES menu_item(id),
    order_id      INTEGER REFERENCES customer_order(id),
    created_by    INTEGER REFERENCES app_user(id),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT stock_movement_sign CHECK (
        (type = 'entrada' AND quantity > 0)
        OR (type IN ('saida','producao','venda','desperdicio') AND quantity < 0)
        OR (type = 'ajuste' AND quantity <> 0)
    )
);

CREATE FUNCTION apply_stock_movement() RETURNS trigger AS $$
BEGIN
    UPDATE ingredient SET stock = stock + NEW.quantity WHERE id = NEW.ingredient_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_stock_movement_apply AFTER INSERT ON stock_movement
    FOR EACH ROW EXECUTE FUNCTION apply_stock_movement();
CREATE TRIGGER trg_stock_movement_readonly BEFORE UPDATE OR DELETE ON stock_movement
    FOR EACH ROW EXECUTE FUNCTION forbid_change();

-- ---------------------------------------------------------------
-- Movimentos de estoque de ITENS PRONTOS (só itens 'batch')
--   producao    unidades prontas acrescentadas (>0)
--   venda       unidades vendidas (<0)
--   desperdicio unidades estragadas/sobras deitadas fora (<0)
--   ajuste      correção de contagem (qualquer sinal)
-- ---------------------------------------------------------------
CREATE TABLE item_stock_movement (
    id           SERIAL PRIMARY KEY,
    menu_item_id INTEGER NOT NULL REFERENCES menu_item(id),
    type         TEXT NOT NULL CHECK (type IN ('producao','venda','desperdicio','ajuste')),
    quantity     INTEGER NOT NULL,
    note         TEXT,
    order_id     INTEGER REFERENCES customer_order(id),
    created_by   INTEGER REFERENCES app_user(id),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT item_stock_movement_sign CHECK (
        (type = 'producao' AND quantity > 0)
        OR (type IN ('venda','desperdicio') AND quantity < 0)
        OR (type = 'ajuste' AND quantity <> 0)
    )
);

-- Se o item não for 'batch', o UPDATE viola stock_quantity_only_for_batch
-- e o movimento é recusado.
CREATE FUNCTION apply_item_stock_movement() RETURNS trigger AS $$
BEGIN
    UPDATE menu_item SET stock_quantity = stock_quantity + NEW.quantity
    WHERE id = NEW.menu_item_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_item_stock_movement_apply AFTER INSERT ON item_stock_movement
    FOR EACH ROW EXECUTE FUNCTION apply_item_stock_movement();
CREATE TRIGGER trg_item_stock_movement_readonly BEFORE UPDATE OR DELETE ON item_stock_movement
    FOR EACH ROW EXECUTE FUNCTION forbid_change();

-- ---------------------------------------------------------------
-- Chamadas ao empregado
-- ---------------------------------------------------------------
CREATE TABLE waiter_call (
    id           SERIAL PRIMARY KEY,
    table_number INTEGER NOT NULL REFERENCES cafe_table(number),
    kind         TEXT NOT NULL DEFAULT 'assist' CHECK (kind IN ('assist','bill')),
    status       TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','attended')),
    note         TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    attended_at  TIMESTAMPTZ,
    CONSTRAINT attended_has_date CHECK ((status = 'attended') = (attended_at IS NOT NULL))
);

-- Uma única chamada pendente por mesa e por tipo (impede cliques repetidos).
CREATE UNIQUE INDEX waiter_call_one_pending_key
    ON waiter_call (table_number, kind) WHERE status = 'pending';

-- ---------------------------------------------------------------
-- Financeiro: despesas. A receita vem dos pedidos com status 'paid'.
-- Atenção: se uma compra de ingredientes for registada como 'entrada' de
-- estoque E como despesa 'compras', não somar as duas nos relatórios.
-- ---------------------------------------------------------------
CREATE TABLE expense (
    id           SERIAL PRIMARY KEY,
    description  TEXT NOT NULL,
    amount       NUMERIC(10,2) NOT NULL CHECK (amount >= 0),
    category     TEXT NOT NULL DEFAULT 'outro'
                 CHECK (category IN ('compras','pessoal','renda','servicos','outro')),
    expense_date DATE NOT NULL DEFAULT CURRENT_DATE,
    note         TEXT,
    created_by   INTEGER REFERENCES app_user(id)   -- quem registou a despesa
);

-- ---------------------------------------------------------------
-- Eventos
-- ---------------------------------------------------------------
CREATE TABLE event (
    id             SERIAL PRIMARY KEY,
    title_pt       TEXT NOT NULL,
    title_en       TEXT,
    title_es       TEXT,
    description_pt TEXT,
    description_en TEXT,
    description_es TEXT,
    event_date     DATE NOT NULL,
    event_time     TIME,
    image_url      TEXT,
    published      BOOLEAN NOT NULL DEFAULT TRUE,
    auto_translated TEXT[] NOT NULL DEFAULT '{}'
);

-- ---------------------------------------------------------------
-- Índices (chaves estrangeiras e consultas frequentes)
-- ---------------------------------------------------------------
CREATE INDEX idx_menu_item_category     ON menu_item (category_id);
CREATE INDEX idx_recipe_ingredient      ON recipe_item (ingredient_id);
CREATE INDEX idx_order_status_created   ON customer_order (status, created_at DESC);
CREATE INDEX idx_order_table_status     ON customer_order (table_number, status);
CREATE INDEX idx_order_paid_at          ON customer_order (paid_at) WHERE status = 'paid';
CREATE INDEX idx_order_item_order       ON order_item (order_id);
CREATE INDEX idx_order_item_menu_item   ON order_item (menu_item_id);
CREATE INDEX idx_order_history_order    ON order_status_history (order_id, changed_at);
CREATE INDEX idx_stock_mov_ingredient   ON stock_movement (ingredient_id, created_at DESC);
CREATE INDEX idx_stock_mov_order        ON stock_movement (order_id);
CREATE INDEX idx_item_stock_mov_item    ON item_stock_movement (menu_item_id, created_at DESC);
CREATE INDEX idx_waiter_call_status     ON waiter_call (status, created_at DESC);
CREATE INDEX idx_expense_date           ON expense (expense_date);

-- ---------------------------------------------------------------
-- Views (alimentam o painel do admin e as análises)
-- ---------------------------------------------------------------

-- Alerta "Artigos no limite mínimo" (inclui estoque negativo).
CREATE VIEW low_stock_ingredient AS
SELECT id, name, unit, stock, min_stock
FROM ingredient
WHERE active AND stock <= min_stock;

-- Total de cada pedido, calculado a partir das linhas.
CREATE VIEW v_order_total AS
SELECT o.id AS order_id,
       COALESCE(SUM(i.quantity * i.unit_price), 0)::NUMERIC(10,2) AS total
FROM customer_order o
LEFT JOIN order_item i ON i.order_id = o.id
GROUP BY o.id;

-- Faturação por dia, no fuso de Lisboa (só pedidos pagos).
CREATE VIEW daily_revenue AS
SELECT (o.paid_at AT TIME ZONE 'Europe/Lisbon')::DATE AS day,
       COUNT(*)                                        AS orders,
       SUM(t.total)                                    AS revenue
FROM customer_order o
JOIN v_order_total t ON t.order_id = o.id
WHERE o.status = 'paid'
GROUP BY 1;

-- Custo da receita e margem bruta por item.
-- O preço ao cliente normalmente já inclui IVA, então esta margem é
-- bruta; para a margem real é preciso descontar o IVA.
CREATE VIEW menu_item_margin AS
SELECT m.id,
       m.name_pt,
       m.price,
       COALESCE(SUM(r.quantity * g.cost_per_unit), 0)::NUMERIC(10,4)           AS recipe_cost,
       (m.price - COALESCE(SUM(r.quantity * g.cost_per_unit), 0))::NUMERIC(10,4) AS gross_margin
FROM menu_item m
LEFT JOIN recipe_item r ON r.menu_item_id = m.id
LEFT JOIN ingredient  g ON g.id = r.ingredient_id
GROUP BY m.id;

-- Itens que precisam de receita e ainda não a têm. É a ÚNICA definição de
-- "item incompleto": o cardápio público esconde estes itens e o painel do
-- admin mostra "falta a receita". Itens com stock_mode 'none' não controlam
-- estoque e por isso nunca precisam de receita.
CREATE VIEW menu_item_recipe_status AS
SELECT m.id AS menu_item_id,
       (m.stock_mode <> 'none'
        AND NOT EXISTS (SELECT 1 FROM recipe_item r WHERE r.menu_item_id = m.id)) AS missing_recipe
FROM menu_item m;
