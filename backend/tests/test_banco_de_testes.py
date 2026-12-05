from app.config import get_db_settings


def test_usa_a_base_de_testes():
    assert get_db_settings()["dbname"] == "cafe_test"


def test_insere_ingrediente_dentro_da_transacao(conn):
    conn.execute("INSERT INTO ingredient (name, unit) VALUES ('Acucar', 'g')")
    total = conn.execute("SELECT count(*) FROM ingredient").fetchone()[0]
    assert total == 1


def test_banco_de_testes_comeca_limpo(conn):
    total = conn.execute("SELECT count(*) FROM ingredient").fetchone()[0]
    assert total == 0