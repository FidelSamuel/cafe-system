-- =====================================================================
-- Migração 006: fotos do cardápio e dos eventos guardadas no banco
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/006_photo.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/006_photo.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- Só cria uma tabela nova: nada do que já existe é alterado.
-- =====================================================================
BEGIN;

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

COMMIT;
