from fastapi.responses import JSONResponse

MAX_FALHAS = 5
BLOQUEIO_MINUTOS = 10


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def segundos_de_bloqueio(conn, email: str) -> int | None:
    row = conn.execute(
        "SELECT CEIL(EXTRACT(EPOCH FROM locked_until - now()))::int "
        "FROM login_attempt "
        "WHERE email = %s AND locked_until > now()",
        (email,),
    ).fetchone()
    if row is None:
        return None
    return max(row[0], 1)


def registar_falha(conn, email: str) -> None:
    conn.execute(
        "INSERT INTO login_attempt (email, failures, last_failed_at) "
        "VALUES (%s, 1, now()) "
        "ON CONFLICT (email) DO UPDATE SET "
        "failures = CASE "
        "WHEN login_attempt.locked_until IS NOT NULL "
        "AND login_attempt.locked_until <= now() THEN 1 "
        "ELSE login_attempt.failures + 1 END, "
        "locked_until = CASE "
        "WHEN login_attempt.locked_until IS NOT NULL "
        "AND login_attempt.locked_until <= now() THEN NULL "
        "WHEN login_attempt.failures + 1 >= %s "
        "THEN now() + make_interval(mins => %s) "
        "ELSE login_attempt.locked_until END, "
        "last_failed_at = now()",
        (email, MAX_FALHAS, BLOQUEIO_MINUTOS),
    )


def limpar_falhas(conn, email: str) -> None:
    conn.execute("DELETE FROM login_attempt WHERE email = %s", (email,))


def limpar_antigos(conn) -> None:
    conn.execute(
        "DELETE FROM login_attempt "
        "WHERE last_failed_at < now() - interval '1 day' "
        "AND (locked_until IS NULL OR locked_until <= now())"
    )
    conn.execute("DELETE FROM auth_session WHERE expires_at < now()")


def resposta_bloqueado(segundos: int) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Demasiadas tentativas. Tente novamente mais tarde."
        },
        headers={"Retry-After": str(segundos)},
    )