-- =====================================================================
-- Migração 002: bloqueio de login por tentativas e limpeza de sessões
--   psql -v ON_ERROR_STOP=1 -d cafe_dev  -f database/migrations/002_login_attempt.sql
--   psql -v ON_ERROR_STOP=1 -d cafe_test -f database/migrations/002_login_attempt.sql
-- Bases novas não precisam: o schema.sql já tem tudo isto.
-- =====================================================================
BEGIN;

CREATE INDEX auth_session_expires_idx ON auth_session (expires_at);

CREATE TABLE login_attempt (
    email           TEXT PRIMARY KEY CHECK (email = lower(email)),
    failures        INTEGER NOT NULL DEFAULT 0 CHECK (failures >= 0),
    locked_until    TIMESTAMPTZ,
    last_failed_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX login_attempt_last_failed_idx ON login_attempt (last_failed_at);

COMMIT;
