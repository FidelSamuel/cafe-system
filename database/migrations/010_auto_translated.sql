-- =====================================================================
-- Migração 010: que textos foram traduzidos automaticamente
--   psql -U cafe_app -d cafe_dev  -v ON_ERROR_STOP=1 -f database/migrations/010_auto_translated.sql
--   psql -U cafe_app -d cafe_test -v ON_ERROR_STOP=1 -f database/migrations/010_auto_translated.sql
-- Bases novas não precisam: o schema.sql já tem as colunas.
-- Guarda os nomes das colunas, por exemplo {name_en,description_es}. O que já está
-- escrito fica de fora da lista: foi uma pessoa que o escreveu, e não se mexe.
-- =====================================================================
BEGIN;

ALTER TABLE category  ADD COLUMN auto_translated TEXT[] NOT NULL DEFAULT '{}';
ALTER TABLE menu_item ADD COLUMN auto_translated TEXT[] NOT NULL DEFAULT '{}';
ALTER TABLE event     ADD COLUMN auto_translated TEXT[] NOT NULL DEFAULT '{}';

COMMIT;
