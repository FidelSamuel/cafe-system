import os

import pytest

# Todos os testes usam a base de testes, nunca a cafe_dev.
os.environ["DB_NAME"] = "cafe_test"

from app.db import get_connection  # noqa: E402


@pytest.fixture
def conn():
    """Entrega uma conexão ao teste e desfaz tudo no final (ROLLBACK)."""
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()