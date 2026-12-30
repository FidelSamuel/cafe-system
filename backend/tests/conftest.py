import os

import pytest
from fastapi.testclient import TestClient

# Todos os testes usam a base de testes, nunca a cafe_dev.
os.environ["DB_NAME"] = "cafe_test"
# O teste de CORS não pode depender do .env de cada computador.
os.environ["CORS_ORIGINS"] = "http://localhost:5173,http://127.0.0.1:5173"
# Nenhum teste fala com o DeepL, mesmo que o .env tenha uma chave.
os.environ["DEEPL_API_KEY"] = ""

from app.auth import CurrentUser, get_current_user  # noqa: E402
from app.db import get_connection, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.security import hash_password, hash_token  # noqa: E402

SENHA_DE_TESTE = "senha-de-teste-123"


@pytest.fixture
def conn():
    """Entrega uma conexão ao teste e desfaz tudo no final (ROLLBACK)."""
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


@pytest.fixture
def api(conn):
    """Cliente da API já autenticado como ADMIN, com a MESMA conexão do teste.

    Os testes antigos (estoque, pedidos, cardápio...) usam este cliente e não
    precisam saber de login: o get_current_user é trocado por um admin de teste.
    As verificações de papel (require_admin/require_staff) continuam a correr.
    """
    admin_id = conn.execute(
        "INSERT INTO app_user (email, password_hash, role) "
        "VALUES ('admin.fixture@cafe.test', 'sem-login', 'admin') RETURNING id"
    ).fetchone()[0]
    app.dependency_overrides[get_db] = lambda: conn
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        id=admin_id, email="admin.fixture@cafe.test", role="admin"
    )
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def anon_api(conn):
    """Cliente SEM login falso: o caminho real de autenticação é testado.

    Não use api e anon_api no mesmo teste (partilham o mesmo app).
    """
    app.dependency_overrides[get_db] = lambda: conn
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(conn):
    """Cria uma conta real (senha com hash Argon2) e devolve o id."""
    contador = iter(range(1, 1000))

    def _make_user(role="staff", email=None, password=SENHA_DE_TESTE, active=True):
        email = email or f"{role}{next(contador)}@cafe.test"
        return conn.execute(
            "INSERT INTO app_user (email, password_hash, role, active) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (email, hash_password(password), role, active),
        ).fetchone()[0]

    return _make_user


@pytest.fixture
def login_as(anon_api, make_user):
    """Cria uma conta do papel pedido, faz login de verdade e devolve os headers."""

    contador = iter(range(1, 1000))

    def _login_as(role="staff"):
        email = f"login.{role}.{next(contador)}@cafe.test"
        make_user(role=role, email=email)
        resposta = anon_api.post(
            "/auth/login", json={"email": email, "password": SENHA_DE_TESTE}
        )
        assert resposta.status_code == 200, resposta.text
        return {"Authorization": f"Bearer {resposta.json()['token']}"}

    return _login_as


@pytest.fixture
def make_device(conn):
    """Cria uma mesa com token de dispositivo e devolve (numero, headers do tablet)."""
    contador = iter(range(1, 1000))

    def _make_device(number=None, active=True):
        numero = number or next(contador) + 100
        token = f"token-de-teste-da-mesa-{numero}"
        conn.execute(
            "INSERT INTO cafe_table (number, device_token_hash, active) VALUES (%s, %s, %s)",
            (numero, hash_token(token), active),
        )
        return numero, {"X-Device-Token": token}

    return _make_device
