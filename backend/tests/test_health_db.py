from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_db_responde_ok():
    resposta = client.get("/health/db")
    assert resposta.status_code == 200
    assert resposta.json() == {"database": "ok"}


def test_health_db_retorna_503_quando_o_banco_falha(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "senha-errada")
    resposta = client.get("/health/db")
    assert resposta.status_code == 503