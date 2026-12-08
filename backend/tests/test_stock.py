from decimal import Decimal


def criar_farinha(api):
    return api.post("/ingredients", json={"name": "Farinha", "unit": "g"}).json()["id"]


def test_entrada_aumenta_o_estoque(api):
    id_farinha = criar_farinha(api)
    resposta = api.post(f"/ingredients/{id_farinha}/entries", json={"quantity": "10000"})
    assert resposta.status_code == 201
    ingrediente = api.get(f"/ingredients/{id_farinha}").json()
    assert Decimal(ingrediente["stock"]) == Decimal("10000")


def test_entradas_somam_com_casas_decimais(api):
    id_farinha = criar_farinha(api)
    api.post(f"/ingredients/{id_farinha}/entries", json={"quantity": "0.1"})
    api.post(f"/ingredients/{id_farinha}/entries", json={"quantity": "0.2"})
    ingrediente = api.get(f"/ingredients/{id_farinha}").json()
    assert Decimal(ingrediente["stock"]) == Decimal("0.3")


def test_entrada_em_ingrediente_inexistente_retorna_404(api):
    resposta = api.post("/ingredients/999999/entries", json={"quantity": "10"})
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Ingrediente não encontrado"


def test_quantidade_zero_retorna_422(api):
    id_farinha = criar_farinha(api)
    resposta = api.post(f"/ingredients/{id_farinha}/entries", json={"quantity": "0"})
    assert resposta.status_code == 422


def test_quantidade_negativa_retorna_422(api):
    id_farinha = criar_farinha(api)
    resposta = api.post(f"/ingredients/{id_farinha}/entries", json={"quantity": "-5"})
    assert resposta.status_code == 422


def test_quantidade_com_casas_demais_retorna_422(api):
    id_farinha = criar_farinha(api)
    resposta = api.post(f"/ingredients/{id_farinha}/entries", json={"quantity": "1.2345"})
    assert resposta.status_code == 422