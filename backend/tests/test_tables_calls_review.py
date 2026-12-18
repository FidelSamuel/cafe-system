def test_numero_de_mesa_gigante_retorna_422(api):
    resposta = api.post("/tables", json={"number": 10_000_000_000})
    assert resposta.status_code == 422


def test_chamada_em_mesa_desativada_retorna_404(api, conn):
    api.post("/tables", json={"number": 7})
    conn.execute("UPDATE cafe_table SET active = FALSE WHERE number = 7")
    resposta = api.post("/tables/7/calls", json={"kind": "assist"})
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Mesa não encontrada"


def test_observacao_muito_longa_retorna_422(api):
    api.post("/tables", json={"number": 7})
    resposta = api.post("/tables/7/calls", json={"kind": "assist", "note": "x" * 201})
    assert resposta.status_code == 422


def test_observacao_de_200_caracteres_e_aceita(api):
    api.post("/tables", json={"number": 7})
    resposta = api.post("/tables/7/calls", json={"kind": "assist", "note": "x" * 200})
    assert resposta.status_code == 201
