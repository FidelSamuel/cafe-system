from typing import Annotated, TypeAlias

import psycopg
from fastapi import Depends

from app.config import get_db_settings


def get_connection():
    return psycopg.connect(**get_db_settings(), connect_timeout=3)


def get_db():
    """Entrega uma conexão a cada pedido: salva se deu certo, desfaz se deu erro."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# A conexão é entregue à rota, e o commit/rollback acontece ANTES de a resposta ser enviada.
DbConn: TypeAlias = Annotated[psycopg.Connection, Depends(get_db, scope="function")]