-- =====================================================================
-- Migração 005: código único de cada envio do tablet (evita pedidos em dobro)
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/005_order_client_key.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/005_order_client_key.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- Só acrescenta uma coluna opcional: os pedidos que já existam ficam com client_key vazio.
-- =====================================================================
BEGIN;

ALTER TABLE customer_order ADD COLUMN client_key UUID;

-- O mesmo código não pode criar dois pedidos na mesma mesa.
CREATE UNIQUE INDEX customer_order_client_key
    ON customer_order (table_number, client_key) WHERE client_key IS NOT NULL;

COMMIT;
