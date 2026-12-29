-- =====================================================================
-- Migração 007: distinguir "não tem alergénios" de "ninguém preencheu"
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/007_allergen_free.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/007_allergen_free.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- Os itens que já existem ficam por confirmar, de propósito: ninguém os confirmou.
-- =====================================================================
BEGIN;

ALTER TABLE menu_item ADD COLUMN allergen_free BOOLEAN NOT NULL DEFAULT FALSE;

COMMIT;
