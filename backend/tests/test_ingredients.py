def test_cadastra_ingrediente(api):
    resposta = api.post("/ingredients", json={"name": "Farinha", "unit": "g"})
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["name"] == "Farinha"
    assert corpo["unit"] == "g"
    assert "id" in corpo


def test_lista_ingredientes(api):
    api.post("/ingredients", json={"name": "Farinha", "unit": "g"})
    resposta = api.get("/ingredients")
    assert resposta.status_code == 200
    assert [i["name"] for i in resposta.json()] == ["Farinha"]


def test_nome_duplicado_retorna_409(api):
    api.post("/ingredients", json={"name": "Farinha", "unit": "g"})
    resposta = api.post("/ingredients", json={"name": "Farinha", "unit": "g"})
    assert resposta.status_code == 409


def test_unidade_invalida_retorna_422(api):
    resposta = api.post("/ingredients", json={"name": "Farinha", "unit": "kg"})
    assert resposta.status_code == 422


def test_nome_com_maiuscula_diferente_retorna_409(api):
    api.post("/ingredients", json={"name": "Farinha", "unit": "g"})
    resposta = api.post("/ingredients", json={"name": "farinha", "unit": "g"})
    assert resposta.status_code == 409


def test_espacos_nas_pontas_sao_ignorados(api):
    api.post("/ingredients", json={"name": "Farinha", "unit": "g"})
    resposta = api.post("/ingredients", json={"name": "  Farinha  ", "unit": "g"})
    assert resposta.status_code == 409


def test_nome_so_com_espacos_retorna_422(api):
    resposta = api.post("/ingredients", json={"name": "   ", "unit": "g"})
    assert resposta.status_code == 422