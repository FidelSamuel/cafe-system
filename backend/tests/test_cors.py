from fastapi.testclient import TestClient

from app.config import get_cors_origins
from app.main import app

client = TestClient(app)

ORIGEM_REACT = "http://localhost:5173"
ORIGEM_ESTRANHA = "http://site-estranho.example"


def _pre_voo(origem, metodo="GET", cabecalhos=None):
    """O 'pedido de permissão' que o navegador faz antes da chamada real."""
    pedido = {
        "Origin": origem,
        "Access-Control-Request-Method": metodo,
    }
    if cabecalhos:
        pedido["Access-Control-Request-Headers"] = cabecalhos
    return client.options("/health", headers=pedido)


def test_origem_do_react_recebe_permissao():
    resposta = client.get("/health", headers={"Origin": ORIGEM_REACT})
    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == ORIGEM_REACT


def test_permissao_nunca_e_para_todos():
    resposta = client.get("/health", headers={"Origin": ORIGEM_REACT})
    assert resposta.headers["access-control-allow-origin"] != "*"


def test_origem_desconhecida_nao_recebe_permissao():
    resposta = client.get("/health", headers={"Origin": ORIGEM_ESTRANHA})
    assert "access-control-allow-origin" not in resposta.headers


def test_pre_voo_de_origem_desconhecida_e_recusado():
    resposta = _pre_voo(ORIGEM_ESTRANHA)
    assert resposta.status_code == 400
    assert "access-control-allow-origin" not in resposta.headers


def test_pre_voo_aceita_os_cabecalhos_de_login():
    resposta = _pre_voo(
        ORIGEM_REACT, "POST", "authorization,content-type,x-device-token"
    )
    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == ORIGEM_REACT


def test_pre_voo_recusa_cabecalho_nao_previsto():
    resposta = _pre_voo(ORIGEM_REACT, "GET", "x-qualquer-coisa")
    assert resposta.status_code == 400


def test_pre_voo_aceita_todos_os_metodos_que_a_api_usa():
    for metodo in ["GET", "POST", "PUT", "PATCH", "DELETE"]:
        resposta = _pre_voo(ORIGEM_REACT, metodo)
        assert resposta.status_code == 200, metodo


def test_pre_voo_recusa_metodo_nao_usado():
    resposta = _pre_voo(ORIGEM_REACT, "TRACE")
    assert resposta.status_code == 400


def test_pagina_consegue_ler_o_tempo_de_espera_do_login():
    # Sem isto o JavaScript não vê o Retry-After do bloqueio (429).
    resposta = client.get("/health", headers={"Origin": ORIGEM_REACT})
    assert resposta.headers["access-control-expose-headers"] == "Retry-After"


def test_sem_credenciais_de_cookie():
    # O login usa o cabeçalho Authorization, não cookies.
    resposta = client.get("/health", headers={"Origin": ORIGEM_REACT})
    assert "access-control-allow-credentials" not in resposta.headers


def test_origens_por_omissao_sao_so_o_servidor_do_react(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert get_cors_origins() == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_origens_vem_da_variavel_de_ambiente(monkeypatch):
    monkeypatch.setenv(
        "CORS_ORIGINS", "https://cantinho.example , https://www.cantinho.example,"
    )
    assert get_cors_origins() == [
        "https://cantinho.example",
        "https://www.cantinho.example",
    ]
