-- =====================================================================
-- Migração 001: login com sessões (rodar UMA vez em cada base que já existe)
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/001_auth_session.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/001_auth_session.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- =====================================================================
BEGIN;

CREATE UNIQUE INDEX app_user_email_lower_key ON app_user (lower(email));

CREATE TABLE auth_session (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at  TIMESTAMPTZ NOT NULL,
    CHECK (expires_at > created_at)
);
CREATE INDEX auth_session_user_idx ON auth_session (user_id);

COMMIT;
