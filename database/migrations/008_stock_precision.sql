-- =====================================================================
-- Migração 008: mais casas decimais nos custos e nas receitas, e "dá para N"
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/008_stock_precision.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/008_stock_precision.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- Com 4 casas, 0,85 €/L (0,00085 €/ml) era guardado como 0,0009: um erro de 6%.
-- Nenhum valor existente muda. A view é refeita porque o PostgreSQL não deixa
-- alterar o tipo de uma coluna que uma view usa.
-- =====================================================================
BEGIN;

DROP VIEW menu_item_margin;

ALTER TABLE ingredient     ALTER COLUMN cost_per_unit TYPE NUMERIC(12,6);
ALTER TABLE stock_movement ALTER COLUMN unit_cost     TYPE NUMERIC(12,6);
ALTER TABLE recipe_item    ALTER COLUMN quantity      TYPE NUMERIC(14,6);
ALTER TABLE menu_item ADD COLUMN recipe_yield INTEGER NOT NULL DEFAULT 1
    CHECK (recipe_yield BETWEEN 1 AND 1000);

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

COMMIT;
