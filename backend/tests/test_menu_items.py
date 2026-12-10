from decimal import Decimal


def criar_item(api, nome="Biscoito", preco="1.50", modo="batch"):
    resposta = api.post("/menu-items", json={"name_pt": nome, "price": preco, "stock_mode": modo})
    return resposta.json()["id"]


def criar_ingrediente(api, nome):
    return api.post("/ingredients", json={"name": nome, "unit": "g"}).json()["id"]


def test_cadastra_item(api):
    resposta = api.post(
        "/menu-items",
        json={"name_pt": "Biscoito", "name_en": "Cookie", "price": "1.50", "stock_mode": "batch"},
    )
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["name_pt"] == "Biscoito"
    assert corpo["name_en"] == "Cookie"
    assert Decimal(corpo["price"]) == Decimal("1.50")
    assert corpo["stock_mode"] == "batch"
    assert corpo["stock_quantity"] == 0


def test_preco_negativo_retorna_422(api):
    resposta = api.post("/menu-items", json={"name_pt": "Biscoito", "price": "-1"})
    assert resposta.status_code == 422


def test_modo_de_estoque_invalido_retorna_422(api):
    resposta = api.post(
        "/menu-items", json={"name_pt": "Biscoito", "price": "1", "stock_mode": "magico"}
    )
    assert resposta.status_code == 422


def test_lista_itens_em_ordem_alfabetica(api):
    criar_item(api, "Galao", "2.20", "on_demand")
    criar_item(api, "Biscoito", "1.50", "batch")
    resposta = api.get("/menu-items")
    assert resposta.status_code == 200
    assert [item["name_pt"] for item in resposta.json()] == ["Biscoito", "Galao"]


def test_item_inexistente_retorna_404(api):
    resposta = api.get("/menu-items/999999")
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Item não encontrado"


def test_define_receita_e_consulta(api):
    farinha = criar_ingrediente(api, "Farinha")
    biscoito = criar_item(api)
    resposta = api.put(
        f"/menu-items/{biscoito}/recipe",
        json={"lines": [{"ingredient_id": farinha, "quantity": "25"}]},
    )
    assert resposta.status_code == 200
    item = api.get(f"/menu-items/{biscoito}").json()
    assert [(linha["ingredient_name"], Decimal(linha["quantity"])) for linha in item["recipe"]] == [
        ("Farinha", Decimal("25"))
    ]


def test_nova_receita_substitui_a_anterior(api):
    farinha = criar_ingrediente(api, "Farinha")
    acucar = criar_ingrediente(api, "Acucar")
    biscoito = criar_item(api)
    api.put(f"/menu-items/{biscoito}/recipe", json={"lines": [{"ingredient_id": farinha, "quantity": "25"}]})
    api.put(f"/menu-items/{biscoito}/recipe", json={"lines": [{"ingredient_id": acucar, "quantity": "10"}]})
    item = api.get(f"/menu-items/{biscoito}").json()
    assert [linha["ingredient_name"] for linha in item["recipe"]] == ["Acucar"]


def test_receita_com_ingrediente_inexistente_retorna_422(api):
    biscoito = criar_item(api)
    resposta = api.put(
        f"/menu-items/{biscoito}/recipe",
        json={"lines": [{"ingredient_id": 999999, "quantity": "25"}]},
    )
    assert resposta.status_code == 422
    assert "999999" in resposta.json()["detail"]


def test_receita_com_ingrediente_repetido_retorna_422(api):
    farinha = criar_ingrediente(api, "Farinha")
    biscoito = criar_item(api)
    resposta = api.put(
        f"/menu-items/{biscoito}/recipe",
        json={"lines": [
            {"ingredient_id": farinha, "quantity": "25"},
            {"ingredient_id": farinha, "quantity": "5"},
        ]},
    )
    assert resposta.status_code == 422


def test_receita_de_item_sem_controle_retorna_409(api):
    farinha = criar_ingrediente(api, "Farinha")
    vinho = criar_item(api, "Vinho", "4.00", "none")
    resposta = api.put(
        f"/menu-items/{vinho}/recipe",
        json={"lines": [{"ingredient_id": farinha, "quantity": "25"}]},
    )
    assert resposta.status_code == 409


def test_fluxo_completo_pela_api(api):
    farinha = criar_ingrediente(api, "Farinha")
    api.post(f"/ingredients/{farinha}/entries", json={"quantity": "10000"})
    biscoito = criar_item(api)
    api.put(f"/menu-items/{biscoito}/recipe", json={"lines": [{"ingredient_id": farinha, "quantity": "25"}]})

    resposta = api.post(f"/menu-items/{biscoito}/production", json={"quantity": 20})

    assert resposta.status_code == 201
    assert resposta.json()["stock_quantity"] == 20
    assert Decimal(api.get(f"/ingredients/{farinha}").json()["stock"]) == Decimal("9500")

def test_lista_nao_traz_receita_enganosa(api):
    api.post("/menu-items", json={"name_pt": "Biscoito", "price": "1", "stock_mode": "batch"})
    lista = api.get("/menu-items").json()
    assert "recipe" not in lista[0]


def test_categoria_inexistente_retorna_422(api):
    resposta = api.post(
        "/menu-items", json={"name_pt": "Biscoito", "price": "1", "category_id": 999999}
    )
    assert resposta.status_code == 422


def test_item_arquivado_some_da_lista_e_do_detalhe(api, conn):
    velho = api.post("/menu-items", json={"name_pt": "Velho", "price": "1"}).json()["id"]
    conn.execute("UPDATE menu_item SET active = FALSE WHERE id = %s", (velho,))
    assert [item["name_pt"] for item in api.get("/menu-items").json()] == []
    assert api.get(f"/menu-items/{velho}").status_code == 404