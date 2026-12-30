-- =====================================================================
-- Migração 009: o nome de cada pessoa da equipa
--   psql -U cafe_app -d cafe_dev  -v ON_ERROR_STOP=1 -f database/migrations/009_user_name.sql
--   psql -U cafe_app -d cafe_test -v ON_ERROR_STOP=1 -f database/migrations/009_user_name.sql
-- Bases novas não precisam: o schema.sql já tem a coluna.
-- Fica vazio nas contas que já existem. O painel mostra o e-mail até se dar um nome.
-- =====================================================================
BEGIN;

ALTER TABLE app_user ADD COLUMN name TEXT CHECK (btrim(name) <> '');

COMMIT;
