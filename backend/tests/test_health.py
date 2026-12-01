from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_responde_ok():
    resposta = client.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}

def test_rota_inexistente_retorna_404():
    resposta = client.get("/rota-que-nao-existe")
    assert resposta.status_code == 404

def test_raiz_aponta_para_a_documentacao():
    resposta = client.get("/")
    assert resposta.status_code == 200
    assert resposta.json()["documentacao"] == "/docs"