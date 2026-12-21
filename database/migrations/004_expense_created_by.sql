-- =====================================================================
-- Migração 004: guardar quem registou cada despesa
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/004_expense_created_by.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/004_expense_created_by.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- Só acrescenta uma coluna opcional: as despesas que já existam ficam com created_by vazio.
-- =====================================================================
BEGIN;

ALTER TABLE expense ADD COLUMN created_by INTEGER REFERENCES app_user(id);

COMMIT;
