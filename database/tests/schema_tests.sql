-- =====================================================================
-- Testes do esquema (rodar DEPOIS de schema.sql, numa base de testes)
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f schema_tests.sql
-- Tudo corre dentro de uma transação que termina em ROLLBACK, então não
-- deixa dados. Se algum teste falhar, o psql para e mostra qual.
-- =====================================================================
BEGIN;

-- Ajudante: garante que um comando FALHA (usado nos testes de regras).
CREATE FUNCTION pg_temp.expect_error(sql TEXT) RETURNS VOID AS $$
BEGIN
    BEGIN
        EXECUTE sql;
    EXCEPTION WHEN OTHERS THEN
        RETURN;   -- falhou, como esperado
    END;
    RAISE EXCEPTION 'Era esperado um erro, mas o comando passou: %', sql;
END;
$$ LANGUAGE plpgsql;

-- ---------------- Dados de teste ----------------
INSERT INTO app_user (email, password_hash, role) VALUES ('dono@cafe.pt', 'x', 'admin');
INSERT INTO cafe_table (number) VALUES (1), (2);
INSERT INTO ingredient (name, unit, min_stock, cost_per_unit) VALUES
    ('Farinha',      'g',  500, 0.0012),
    ('Café em grão', 'g',  200, 0.0200),
    ('Leite',        'ml', 1000, 0.0010);
INSERT INTO menu_item (name_pt, price, stock_mode) VALUES
    ('Biscoito',    1.50, 'batch'),
    ('Galão',       2.20, 'on_demand'),
    ('Vinho tinto', 4.00, 'none');
INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity)
SELECT m.id, i.id, v.q FROM (VALUES
    ('Biscoito', 'Farinha',      25),
    ('Galão',    'Café em grão',  9),
    ('Galão',    'Leite',       150)
) AS v(item, ing, q)
JOIN menu_item m ON m.name_pt = v.item
JOIN ingredient i ON i.name  = v.ing;

-- ---------------- T1: entrada de estoque ----------------
INSERT INTO stock_movement (ingredient_id, type, quantity, unit_cost)
SELECT id, 'entrada', 10000, 0.0012 FROM ingredient WHERE name = 'Farinha';
DO $$ BEGIN
    IF (SELECT stock FROM ingredient WHERE name = 'Farinha') <> 10000 THEN
        RAISE EXCEPTION 'T1 falhou: entrada não atualizou o saldo';
    END IF;
    RAISE NOTICE 'OK T1: entrada de 10000 g de farinha';
END $$;

-- ---------------- T2: produção em lote (20 biscoitos) ----------------
-- 20 biscoitos x 25 g = 500 g de farinha
INSERT INTO item_stock_movement (menu_item_id, type, quantity)
SELECT id, 'producao', 20 FROM menu_item WHERE name_pt = 'Biscoito';
INSERT INTO stock_movement (ingredient_id, type, quantity, menu_item_id)
SELECT r.ingredient_id, 'producao', -(r.quantity * 20), r.menu_item_id
FROM recipe_item r JOIN menu_item m ON m.id = r.menu_item_id WHERE m.name_pt = 'Biscoito';
DO $$ BEGIN
    IF (SELECT stock FROM ingredient WHERE name = 'Farinha') <> 9500 THEN
        RAISE EXCEPTION 'T2 falhou: farinha deveria ser 9500';
    END IF;
    IF (SELECT stock_quantity FROM menu_item WHERE name_pt = 'Biscoito') <> 20 THEN
        RAISE EXCEPTION 'T2 falhou: biscoitos prontos deveriam ser 20';
    END IF;
    RAISE NOTICE 'OK T2: produção de 20 biscoitos desconta 500 g de farinha';
END $$;

-- ---------------- T3: venda de item em lote ----------------
INSERT INTO item_stock_movement (menu_item_id, type, quantity)
SELECT id, 'venda', -3 FROM menu_item WHERE name_pt = 'Biscoito';
DO $$ BEGIN
    IF (SELECT stock_quantity FROM menu_item WHERE name_pt = 'Biscoito') <> 17 THEN
        RAISE EXCEPTION 'T3 falhou: deveriam restar 17 biscoitos';
    END IF;
    RAISE NOTICE 'OK T3: venda de 3 biscoitos deixa 17 prontos';
END $$;

-- ---------------- T4: item feito na hora (galão) ----------------
INSERT INTO stock_movement (ingredient_id, type, quantity)
SELECT id, 'entrada', 250 FROM ingredient WHERE name = 'Café em grão';
INSERT INTO stock_movement (ingredient_id, type, quantity)
SELECT id, 'entrada', 5000 FROM ingredient WHERE name = 'Leite';
INSERT INTO stock_movement (ingredient_id, type, quantity)
SELECT r.ingredient_id, 'venda', -r.quantity
FROM recipe_item r JOIN menu_item m ON m.id = r.menu_item_id WHERE m.name_pt = 'Galão';
DO $$ BEGIN
    IF (SELECT stock FROM ingredient WHERE name = 'Café em grão') <> 241 THEN
        RAISE EXCEPTION 'T4 falhou: café deveria ser 241';
    END IF;
    IF (SELECT stock FROM ingredient WHERE name = 'Leite') <> 4850 THEN
        RAISE EXCEPTION 'T4 falhou: leite deveria ser 4850';
    END IF;
    RAISE NOTICE 'OK T4: um galão desconta 9 g de café e 150 ml de leite';
END $$;

-- ---------------- T5: sinais inválidos nos movimentos ----------------
SELECT pg_temp.expect_error($q$
    INSERT INTO stock_movement (ingredient_id, type, quantity)
    SELECT id, 'entrada', -5 FROM ingredient WHERE name = 'Farinha' $q$);
SELECT pg_temp.expect_error($q$
    INSERT INTO stock_movement (ingredient_id, type, quantity)
    SELECT id, 'producao', 5 FROM ingredient WHERE name = 'Farinha' $q$);
SELECT pg_temp.expect_error($q$
    INSERT INTO stock_movement (ingredient_id, type, quantity)
    SELECT id, 'ajuste', 0 FROM ingredient WHERE name = 'Farinha' $q$);
DO $$ BEGIN RAISE NOTICE 'OK T5: movimentos com sinal errado são recusados'; END $$;

-- ---------------- T6: item que não é em lote não tem unidades prontas ----------------
SELECT pg_temp.expect_error($q$
    INSERT INTO item_stock_movement (menu_item_id, type, quantity)
    SELECT id, 'producao', 10 FROM menu_item WHERE name_pt = 'Galão' $q$);
DO $$ BEGIN RAISE NOTICE 'OK T6: não se produz unidades prontas de item feito na hora'; END $$;

-- ---------------- T7: movimentos são só de acrescentar ----------------
SELECT pg_temp.expect_error('UPDATE stock_movement SET note = ''x''');
SELECT pg_temp.expect_error('DELETE FROM stock_movement');
SELECT pg_temp.expect_error('UPDATE item_stock_movement SET note = ''x''');
SELECT pg_temp.expect_error('DELETE FROM item_stock_movement');
DO $$ BEGIN RAISE NOTICE 'OK T7: histórico de estoque não pode ser editado nem apagado'; END $$;

-- ---------------- T8: estado do pedido ----------------
INSERT INTO customer_order (order_number, table_number) VALUES ('A-0001', 1);
INSERT INTO order_item (order_id, menu_item_id, name, quantity, unit_price, unit_cost)
SELECT o.id, m.id, m.name_pt, 2, m.price, 0.30
FROM customer_order o, menu_item m WHERE o.order_number = 'A-0001' AND m.name_pt = 'Galão';
INSERT INTO order_item (order_id, menu_item_id, name, quantity, unit_price)
SELECT o.id, m.id, m.name_pt, 1, m.price
FROM customer_order o, menu_item m WHERE o.order_number = 'A-0001' AND m.name_pt = 'Biscoito';

UPDATE customer_order SET status = 'ready' WHERE order_number = 'A-0001';  -- salta 'preparing': permitido
SELECT pg_temp.expect_error($q$
    UPDATE customer_order SET status = 'preparing' WHERE order_number = 'A-0001' $q$);   -- voltar: proibido
SELECT pg_temp.expect_error($q$
    UPDATE customer_order SET status = 'paid', paid_at = now() WHERE order_number = 'A-0001' $q$);  -- sem método
UPDATE customer_order SET status = 'paid', payment_method = 'mbway', paid_at = now()
 WHERE order_number = 'A-0001';
SELECT pg_temp.expect_error($q$
    UPDATE customer_order SET status = 'cancelled' WHERE order_number = 'A-0001' $q$);   -- pago é final
DO $$ BEGIN RAISE NOTICE 'OK T8: regras de transição e de pagamento do pedido'; END $$;

-- ---------------- T9: histórico de estados ----------------
DO $$ BEGIN
    IF (SELECT COUNT(*) FROM order_status_history h
        JOIN customer_order o ON o.id = h.order_id WHERE o.order_number = 'A-0001') <> 3 THEN
        RAISE EXCEPTION 'T9 falhou: esperados 3 registos (pending, ready, paid)';
    END IF;
    RAISE NOTICE 'OK T9: histórico de estados registado automaticamente';
END $$;

-- ---------------- T10: total e faturação ----------------
DO $$ BEGIN
    -- 2 galões x 2,20 + 1 biscoito x 1,50 = 5,90
    IF (SELECT t.total FROM v_order_total t JOIN customer_order o ON o.id = t.order_id
        WHERE o.order_number = 'A-0001') <> 5.90 THEN
        RAISE EXCEPTION 'T10 falhou: total do pedido deveria ser 5,90';
    END IF;
    IF (SELECT SUM(revenue) FROM daily_revenue) <> 5.90 THEN
        RAISE EXCEPTION 'T10 falhou: faturação diária deveria ser 5,90';
    END IF;
    RAISE NOTICE 'OK T10: total do pedido e faturação diária';
END $$;

-- ---------------- T11: alerta de estoque baixo (e estoque negativo) ----------------
INSERT INTO stock_movement (ingredient_id, type, quantity)
SELECT id, 'desperdicio', -100 FROM ingredient WHERE name = 'Café em grão';   -- 241 -> 141 (<= 200)
INSERT INTO stock_movement (ingredient_id, type, quantity)
SELECT id, 'venda', -6000 FROM ingredient WHERE name = 'Leite';               -- 4850 -> -1150 (negativo permitido)
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM low_stock_ingredient WHERE name = 'Café em grão') THEN
        RAISE EXCEPTION 'T11 falhou: café deveria estar em estoque baixo';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM low_stock_ingredient WHERE name = 'Leite' AND stock < 0) THEN
        RAISE EXCEPTION 'T11 falhou: leite negativo deveria aparecer no alerta';
    END IF;
    IF EXISTS (SELECT 1 FROM low_stock_ingredient WHERE name = 'Farinha') THEN
        RAISE EXCEPTION 'T11 falhou: farinha não deveria estar em alerta';
    END IF;
    RAISE NOTICE 'OK T11: alerta de estoque baixo, incluindo saldo negativo';
END $$;

-- ---------------- T12: margem por item ----------------
DO $$ BEGIN
    -- Galão: 9 g x 0,02 + 150 ml x 0,001 = 0,33 de custo; margem 2,20 - 0,33 = 1,87
    IF (SELECT recipe_cost FROM menu_item_margin WHERE name_pt = 'Galão') <> 0.33 THEN
        RAISE EXCEPTION 'T12 falhou: custo do galão deveria ser 0,33';
    END IF;
    IF (SELECT gross_margin FROM menu_item_margin WHERE name_pt = 'Galão') <> 1.87 THEN
        RAISE EXCEPTION 'T12 falhou: margem do galão deveria ser 1,87';
    END IF;
    RAISE NOTICE 'OK T12: custo e margem do galão';
END $$;

-- ---------------- T13: arquivar em vez de apagar ----------------
SELECT pg_temp.expect_error('DELETE FROM ingredient');   -- ingredientes com receita/histórico não se apagam
DO $$ BEGIN RAISE NOTICE 'OK T13: ingrediente com histórico não pode ser apagado'; END $$;

-- ---------------- T14: desperdício de itens em lote ----------------
INSERT INTO item_stock_movement (menu_item_id, type, quantity)
SELECT id, 'desperdicio', -2 FROM menu_item WHERE name_pt = 'Biscoito';

DO $$ BEGIN
    IF (SELECT stock_quantity FROM menu_item WHERE name_pt = 'Biscoito') <> 15 THEN
        RAISE EXCEPTION 'T14 falhou: deveriam sobrar 15 biscoitos';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM item_stock_movement WHERE type = 'desperdicio') THEN
        RAISE EXCEPTION 'T14 falhou: o desperdício não ficou registrado como tal';
    END IF;
    RAISE NOTICE 'OK T14: desperdício de 2 biscoitos deixa 15 prontos';
END $$;

-- ---------------- T15: uma única chamada pendente por mesa e por tipo ----------------
INSERT INTO waiter_call (table_number, kind) VALUES (1, 'assist');
SELECT pg_temp.expect_error($q$
    INSERT INTO waiter_call (table_number, kind) VALUES (1, 'assist') $q$);
INSERT INTO waiter_call (table_number, kind) VALUES (1, 'bill');
INSERT INTO waiter_call (table_number, kind) VALUES (2, 'assist');
UPDATE waiter_call SET status = 'attended', attended_at = now()
 WHERE table_number = 1 AND kind = 'assist';
INSERT INTO waiter_call (table_number, kind) VALUES (1, 'assist');
DO $$ BEGIN RAISE NOTICE 'OK T15: uma única chamada pendente por mesa e por tipo'; END $$;

-- ---------------- T16: e-mail único sem diferenciar maiúsculas; sessão guarda só hash ----------------
SELECT pg_temp.expect_error($q$
    INSERT INTO app_user (email, password_hash, role) VALUES ('DONO@cafe.pt', 'x', 'staff') $q$);
INSERT INTO auth_session (user_id, token_hash, expires_at)
SELECT id, 'hash-1', now() + interval '12 hours' FROM app_user WHERE email = 'dono@cafe.pt';
SELECT pg_temp.expect_error($q$
    INSERT INTO auth_session (user_id, token_hash, expires_at)
    SELECT id, 'hash-1', now() + interval '1 hour' FROM app_user WHERE email = 'dono@cafe.pt' $q$);
SELECT pg_temp.expect_error($q$
    INSERT INTO auth_session (user_id, token_hash, expires_at)
    SELECT id, 'hash-2', now() - interval '1 hour' FROM app_user WHERE email = 'dono@cafe.pt' $q$);
DO $$ BEGIN RAISE NOTICE 'OK T16: e-mail único (maiúsculas) e sessões com hash único'; END $$;

-- ---------------- T17: tentativas de login (e-mail único, minúsculas, sem contagem negativa) ----------------
INSERT INTO login_attempt (email, failures) VALUES ('ana@cafe.pt', 1);
SELECT pg_temp.expect_error($q$ INSERT INTO login_attempt (email, failures) VALUES ('ana@cafe.pt', 2) $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO login_attempt (email, failures) VALUES ('ANA2@cafe.pt', 1) $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO login_attempt (email, failures) VALUES ('rui@cafe.pt', -1) $q$);
DO $$ BEGIN RAISE NOTICE 'OK T17: login_attempt (e-mail único em minúsculas, falhas >= 0)'; END $$;

-- ---------------- T18: visão dos itens sem receita ----------------
-- Biscoito (lote) e Galão (na hora) têm receita; Vinho tinto não controla estoque.
INSERT INTO menu_item (name_pt, price, stock_mode) VALUES
    ('Torrada sem receita', 2.00, 'on_demand'),
    ('Bolo sem receita',    3.00, 'batch');
DO $$ BEGIN
    IF (SELECT array_agg(m.name_pt ORDER BY m.name_pt)
          FROM menu_item_recipe_status s JOIN menu_item m ON m.id = s.menu_item_id
         WHERE s.missing_recipe) IS DISTINCT FROM ARRAY['Bolo sem receita', 'Torrada sem receita'] THEN
        RAISE EXCEPTION 'T18 falhou: só os dois itens sem receita deveriam aparecer';
    END IF;
    IF (SELECT count(*) FROM menu_item_recipe_status) <> (SELECT count(*) FROM menu_item) THEN
        RAISE EXCEPTION 'T18 falhou: a visão deve ter uma linha por item';
    END IF;
END $$;
-- Acrescentar uma receita tira o item da lista; apagar a receita põe de volta.
INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity)
SELECT m.id, i.id, 100 FROM menu_item m, ingredient i
 WHERE m.name_pt = 'Torrada sem receita' AND i.name = 'Farinha';
DELETE FROM recipe_item
 WHERE menu_item_id = (SELECT id FROM menu_item WHERE name_pt = 'Galão');
DO $$ BEGIN
    IF (SELECT array_agg(m.name_pt ORDER BY m.name_pt)
          FROM menu_item_recipe_status s JOIN menu_item m ON m.id = s.menu_item_id
         WHERE s.missing_recipe) IS DISTINCT FROM ARRAY['Bolo sem receita', 'Galão'] THEN
        RAISE EXCEPTION 'T18 falhou: depois de mexer nas receitas a lista está errada';
    END IF;
    RAISE NOTICE 'OK T18: visão menu_item_recipe_status (sem receita só se controla estoque)';
END $$;

-- ---------------- T19: despesa (valor >= 0, categoria válida, quem registou) ----------------
INSERT INTO expense (description, amount, category, created_by)
SELECT 'Leite', 12.30, 'compras', id FROM app_user WHERE email = 'dono@cafe.pt';
INSERT INTO expense (description, amount) VALUES ('Sem autor', 5);   -- created_by é opcional
SELECT pg_temp.expect_error($q$ INSERT INTO expense (description, amount) VALUES ('Negativa', -1) $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO expense (description, amount, category) VALUES ('X', 1, 'luxo') $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO expense (description, amount, created_by) VALUES ('X', 1, 999999) $q$);
DO $$ BEGIN
    IF (SELECT count(*) FROM expense WHERE created_by IS NOT NULL) <> 1 THEN
        RAISE EXCEPTION 'T19 falhou: só a despesa com autor deveria ter created_by';
    END IF;
    RAISE NOTICE 'OK T19: expense (valor, categoria e autor)';
END $$;

-- ---------------- T20: código do envio (sem pedidos em dobro) ----------------
INSERT INTO cafe_table (number) VALUES (9001), (9002);
INSERT INTO customer_order (order_number, table_number, client_key) VALUES
    ('T20-A', 9001, '11111111-1111-4111-8111-111111111111'),
    ('T20-B', 9001, '22222222-2222-4222-8222-222222222222'),
    ('T20-C', 9002, '11111111-1111-4111-8111-111111111111');  -- outra mesa: pode
INSERT INTO customer_order (order_number, table_number) VALUES
    ('T20-D', 9001), ('T20-E', 9001);                         -- sem código: pode repetir
SELECT pg_temp.expect_error($q$ INSERT INTO customer_order (order_number, table_number, client_key)
    VALUES ('T20-F', 9001, '11111111-1111-4111-8111-111111111111') $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO customer_order (order_number, table_number, client_key)
    VALUES ('T20-G', 9001, 'nao-e-uuid') $q$);
DO $$ BEGIN
    IF (SELECT count(*) FROM customer_order WHERE order_number LIKE 'T20-%') <> 5 THEN
        RAISE EXCEPTION 'T20 falhou: deveriam existir exatamente cinco pedidos';
    END IF;
    RAISE NOTICE 'OK T20: client_key (único por mesa, opcional)';
END $$;

-- ---------------- T21: fotos (id é o SHA-256, tamanho limitado) ----------------
INSERT INTO photo (id, content) VALUES (repeat('a', 64), '\x01');
SELECT pg_temp.expect_error($q$ INSERT INTO photo (id, content) VALUES (repeat('a', 64), '\x02') $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO photo (id, content) VALUES ('../segredo', '\x01') $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO photo (id, content) VALUES (repeat('b', 64), '') $q$);
SELECT pg_temp.expect_error($q$ INSERT INTO photo (id, content)
    VALUES (repeat('c', 64), convert_to(repeat('x', 2000001), 'UTF8')) $q$);
DO $$ BEGIN
    IF (SELECT count(*) FROM photo WHERE id = repeat('a', 64)) <> 1 THEN
        RAISE EXCEPTION 'T21 falhou: deveria existir exatamente uma foto';
    END IF;
    RAISE NOTICE 'OK T21: photo (id único e válido, tamanho limitado)';
END $$;

-- ---------------- T22: "sem alergénios" tem de ser confirmado por alguém ----------------
INSERT INTO menu_item (name_pt, price) VALUES ('Item T22', 1);
SELECT pg_temp.expect_error($q$ UPDATE menu_item SET allergen_free = NULL WHERE name_pt = 'Item T22' $q$);
DO $$ BEGIN
    IF (SELECT allergen_free FROM menu_item WHERE name_pt = 'Item T22') THEN
        RAISE EXCEPTION 'T22 falhou: um item novo não pode nascer confirmado';
    END IF;
    RAISE NOTICE 'OK T22: allergen_free (nasce por confirmar)';
END $$;

-- ---------------- T23: precisão dos custos e das receitas ----------------
INSERT INTO ingredient (name, unit, cost_per_unit) VALUES ('Leite T23', 'ml', 0.00085);
INSERT INTO menu_item (name_pt, price, stock_mode, recipe_yield) VALUES ('Bolo T23', 1, 'batch', 12);
INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity)
SELECT m.id, i.id, 500.0 / 12 FROM menu_item m, ingredient i
WHERE m.name_pt = 'Bolo T23' AND i.name = 'Leite T23';
SELECT pg_temp.expect_error($q$ UPDATE menu_item SET recipe_yield = 0 WHERE name_pt = 'Bolo T23' $q$);
DO $$ BEGIN
    IF (SELECT cost_per_unit * 1000 FROM ingredient WHERE name = 'Leite T23') <> 0.85 THEN
        RAISE EXCEPTION 'T23 falhou: 0,85 €/L tem de continuar a ser 0,85 €/L';
    END IF;
    IF (SELECT round(quantity * 12, 3) FROM recipe_item r JOIN menu_item m ON m.id = r.menu_item_id
        WHERE m.name_pt = 'Bolo T23') <> 500 THEN
        RAISE EXCEPTION 'T23 falhou: 12 unidades têm de voltar a gastar 500 ml';
    END IF;
    RAISE NOTICE 'OK T23: precisão dos custos e das receitas';
END $$;

ROLLBACK;
