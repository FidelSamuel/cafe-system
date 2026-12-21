-- =====================================================================
-- Migração 003: visão dos itens sem receita
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/003_menu_item_recipe_status.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/003_menu_item_recipe_status.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- Só cria uma visão: não mexe em tabelas nem em dados.
-- =====================================================================
BEGIN;

-- Itens que precisam de receita e ainda não a têm. É a ÚNICA definição de
-- "item incompleto": o cardápio público esconde estes itens e o painel do
-- admin mostra "falta a receita". Itens com stock_mode 'none' não controlam
-- estoque e por isso nunca precisam de receita.
CREATE VIEW menu_item_recipe_status AS
SELECT m.id AS menu_item_id,
       (m.stock_mode <> 'none'
        AND NOT EXISTS (SELECT 1 FROM recipe_item r WHERE r.menu_item_id = m.id)) AS missing_recipe
FROM menu_item m;

COMMIT;
