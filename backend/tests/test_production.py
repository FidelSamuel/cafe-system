from decimal import Decimal


def criar_ingrediente(conn, nome, unidade="g"):
    return conn.execute(
        "INSERT INTO ingredient (name, unit) VALUES (%s, %s) RETURNING id", (nome, unidade)
    ).fetchone()[0]


def criar_item(conn, nome, modo):
    return conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES (%s, 1.50, %s) RETURNING id",
        (nome, modo),
    ).fetchone()[0]


def definir_receita(conn, item_id, ingrediente_id, quantidade):
    conn.execute(
        "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) VALUES (%s, %s, %s)",
        (item_id, ingrediente_id, quantidade),
    )


def dar_entrada(api, ingrediente_id, quantidade):
    api.post(f"/ingredients/{ingrediente_id}/entries", json={"quantity": quantidade})


def estoque(api, ingrediente_id):
    return Decimal(api.get(f"/ingredients/{ingrediente_id}").json()["stock"])


def test_producao_desconta_ingredientes_e_soma_unidades(api, conn):
    farinha = criar_ingrediente(conn, "Farinha")
    biscoito = criar_item(conn, "Biscoito", "batch")
    definir_receita(conn, biscoito, farinha, 25)
    dar_entrada(api, farinha, "10000")

    resposta = api.post(f"/menu-items/{biscoito}/production", json={"quantity": 20})

    assert resposta.status_code == 201
    assert resposta.json()["stock_quantity"] == 20
    assert estoque(api, farinha) == Decimal("99400")


def test_producao_desconta_varios_ingredientes(api, conn):
    farinha = criar_ingrediente(conn, "Farinha")
    acucar = criar_ingrediente(conn, "Acucar")
    biscoito = criar_item(conn, "Biscoito", "batch")
    definir_receita(conn, biscoito, farinha, 25)
    definir_receita(conn, biscoito, acucar, 10)
    dar_entrada(api, farinha, "1000")
    dar_entrada(api, acucar, "500")

    resposta = api.post(f"/menu-items/{biscoito}/production", json={"quantity": 4})

    assert resposta.status_code == 201
    assert estoque(api, farinha) == Decimal("900")
    assert estoque(api, acucar) == Decimal("460")


def test_producao_permite_estoque_negativo(api, conn):
    farinha = criar_ingrediente(conn, "Farinha")
    biscoito = criar_item(conn, "Biscoito", "batch")
    definir_receita(conn, biscoito, farinha, 25)
    dar_entrada(api, farinha, "100")

    resposta = api.post(f"/menu-items/{biscoito}/production", json={"quantity": 20})

    assert resposta.status_code == 201
    assert estoque(api, farinha) == Decimal("900")


def test_producao_sem_receita_retorna_409(api, conn):
    biscoito = criar_item(conn, "Biscoito", "batch")
    resposta = api.post(f"/menu-items/{biscoito}/production", json={"quantity": 5})
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "O item não tem receita"


def test_producao_de_item_feito_na_hora_retorna_409(api, conn):
    farinha = criar_ingrediente(conn, "Farinha")
    galao = criar_item(conn, "Galao", "on_demand")
    definir_receita(conn, galao, farinha, 9)
    resposta = api.post(f"/menu-items/{galao}/production", json={"quantity": 5})
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "O item não é produzido em lote"


def test_producao_de_item_inexistente_retorna_404(api):
    resposta = api.post("/menu-items/999999/production", json={"quantity": 5})
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Item não encontrado"


def test_quantidade_invalida_retorna_422(api, conn):
    biscoito = criar_item(conn, "Biscoito", "batch")
    for quantidade in (0, -3, 1.5):
        resposta = api.post(f"/menu-items/{biscoito}/production", json={"quantity": quantidade})
        assert resposta.status_code == 422