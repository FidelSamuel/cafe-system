import os

import pytest
from fastapi.testclient import TestClient

# Todos os testes usam a base de testes, nunca a cafe_dev.
os.environ["DB_NAME"] = "cafe_test"

from app.db import get_connection, get_db  # noqa: E402
from app.main import app  # noqa: E402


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
    """Cliente da API que usa a MESMA conexão do teste (e portanto o mesmo rollback)."""
    app.dependency_overrides[get_db] = lambda: conn
    yield TestClient(app)
    app.dependency_overrides.clear()