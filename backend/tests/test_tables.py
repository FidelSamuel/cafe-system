def test_cadastra_mesa(api):
    resposta = api.post("/tables", json={"number": 5})
    assert resposta.status_code == 201
    assert resposta.json() == {"number": 5, "active": True}


def test_mesa_repetida_retorna_409(api):
    api.post("/tables", json={"number": 5})
    resposta = api.post("/tables", json={"number": 5})
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "Já existe uma mesa com esse número"


def test_numero_de_mesa_invalido_retorna_422(api):
    for numero in (0, -1):
        assert api.post("/tables", json={"number": numero}).status_code == 422


def test_lista_mesas_em_ordem_numerica(api):
    for numero in (10, 2, 1):
        api.post("/tables", json={"number": numero})
    resposta = api.get("/tables")
    assert resposta.status_code == 200
    assert [mesa["number"] for mesa in resposta.json()] == [1, 2, 10]
