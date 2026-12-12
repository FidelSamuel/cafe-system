from decimal import Decimal


def criar_mesa(conn, numero=5):
    conn.execute("INSERT INTO cafe_table (number) VALUES (%s)", (numero,))
    return numero


def criar_ingrediente(api, nome):
    return api.post("/ingredients", json={"name": nome, "unit": "g"}).json()["id"]


def criar_item(api, nome="Biscoito", preco="1.50", modo="batch"):
    resposta = api.post("/menu-items", json={"name_pt": nome, "price": preco, "stock_mode": modo})
    return resposta.json()["id"]


def definir_receita(api, item_id, ingredient_id, quantidade):
    api.put(
        f"/menu-items/{item_id}/recipe",
        json={"lines": [{"ingredient_id": ingredient_id, "quantity": quantidade}]},
    )


def dar_entrada(api, ingredient_id, quantidade):
    api.post(f"/ingredients/{ingredient_id}/entries", json={"quantity": quantidade})


def estoque(api, ingredient_id):
    return Decimal(api.get(f"/ingredients/{ingredient_id}").json()["stock"])


def criar_pedido(api, mesa=5, itens=None):
    if itens is None:
        itens = []
    return api.post("/orders", json={"table_number": mesa, "items": itens})


def test_cria_pedido_on_demand_desconta_ingredientes(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    dar_entrada(api, farinha, "10000")
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    definir_receita(api, galao, farinha, "10")

    resposta = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 2}])

    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["status"] == "pending"
    assert corpo["table_number"] == 5
    assert corpo["stock_deducted"] is True
    assert Decimal(corpo["total"]) == Decimal("4.40")
    assert corpo["items"][0]["name"] == "Galao"
    assert Decimal(corpo["items"][0]["unit_price"]) == Decimal("2.20")
    assert estoque(api, farinha) == Decimal("9980")


def test_cria_pedido_batch_desconta_unidades_e_nao_toca_ingredientes(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    dar_entrada(api, farinha, "10000")
    biscoito = criar_item(api)
    definir_receita(api, biscoito, farinha, "25")
    api.post(f"/menu-items/{biscoito}/production", json={"quantity": 20})
    assert estoque(api, farinha) == Decimal("9500")

    resposta = criar_pedido(api, itens=[{"menu_item_id": biscoito, "quantity": 3}])

    assert resposta.status_code == 201
    assert Decimal(api.get(f"/menu-items/{biscoito}").json()["stock_quantity"]) == 17
    assert estoque(api, farinha) == Decimal("9500")


def test_cria_pedido_none_nao_mexe_estoque(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    dar_entrada(api, farinha, "100")
    vinho = criar_item(api, "Vinho", "4.00", "none")

    resposta = criar_pedido(api, itens=[{"menu_item_id": vinho, "quantity": 2}])

    assert resposta.status_code == 201
    assert resposta.json()["stock_deducted"] is False
    assert estoque(api, farinha) == Decimal("100")


def test_cria_pedido_mesa_inexistente_retorna_404(api, conn):
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    resposta = criar_pedido(api, mesa=99, itens=[{"menu_item_id": galao, "quantity": 1}])
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Mesa não encontrada"


def test_cria_pedido_item_inexistente_retorna_404(api, conn):
    criar_mesa(conn)
    resposta = criar_pedido(api, itens=[{"menu_item_id": 999999, "quantity": 1}])
    assert resposta.status_code == 404


def test_cria_pedido_item_repetido_retorna_422(api, conn):
    criar_mesa(conn)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    resposta = criar_pedido(
        api,
        itens=[
            {"menu_item_id": galao, "quantity": 1},
            {"menu_item_id": galao, "quantity": 1},
        ],
    )
    assert resposta.status_code == 422


def test_cria_pedido_quantidade_invalida_retorna_422(api, conn):
    criar_mesa(conn)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    resposta = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 0}])
    assert resposta.status_code == 422


def test_lista_pedidos_filtra_por_status_e_mesa(api, conn):
    criar_mesa(conn, 5)
    criar_mesa(conn, 6)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    criar_pedido(api, mesa=5, itens=[{"menu_item_id": galao, "quantity": 1}])
    criar_pedido(api, mesa=6, itens=[{"menu_item_id": galao, "quantity": 1}])

    assert len(api.get("/orders").json()) == 2
    assert len(api.get("/orders?table_number=5").json()) == 1
    assert len(api.get("/orders?status=pending").json()) == 2
    assert len(api.get("/orders?status=paid").json()) == 0


def test_avanca_estado_e_voltar_atras_retorna_409(api, conn):
    criar_mesa(conn)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    pedido_id = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 1}]).json()["id"]

    resposta = api.patch(f"/orders/{pedido_id}/status", json={"status": "preparing"})
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "preparing"

    resposta = api.patch(f"/orders/{pedido_id}/status", json={"status": "pending"})
    assert resposta.status_code == 409


def test_pagar_marca_pago_com_metodo(api, conn):
    criar_mesa(conn)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    pedido_id = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 1}]).json()["id"]

    resposta = api.post(f"/orders/{pedido_id}/pay", json={"payment_method": "mbway"})
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "paid"
    assert resposta.json()["payment_method"] == "mbway"
    assert resposta.json()["paid_at"] is not None


def test_pagar_sem_metodo_retorna_422(api, conn):
    criar_mesa(conn)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    pedido_id = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 1}]).json()["id"]
    resposta = api.post(f"/orders/{pedido_id}/pay", json={})
    assert resposta.status_code == 422


def test_cancelar_devolve_estoque_on_demand(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    dar_entrada(api, farinha, "10000")
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    definir_receita(api, galao, farinha, "10")
    pedido_id = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 2}]).json()["id"]
    assert estoque(api, farinha) == Decimal("9980")

    resposta = api.post(f"/orders/{pedido_id}/cancel")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelled"
    assert resposta.json()["stock_deducted"] is False
    assert estoque(api, farinha) == Decimal("10000")


def test_cancelar_devolve_unidades_batch(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    dar_entrada(api, farinha, "10000")
    biscoito = criar_item(api)
    definir_receita(api, biscoito, farinha, "25")
    api.post(f"/menu-items/{biscoito}/production", json={"quantity": 20})
    pedido_id = criar_pedido(api, itens=[{"menu_item_id": biscoito, "quantity": 3}]).json()["id"]
    assert api.get(f"/menu-items/{biscoito}").json()["stock_quantity"] == 17

    resposta = api.post(f"/orders/{pedido_id}/cancel")
    assert resposta.status_code == 200
    assert api.get(f"/menu-items/{biscoito}").json()["stock_quantity"] == 20


def test_cancelar_pedido_pago_retorna_409(api, conn):
    criar_mesa(conn)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    pedido_id = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 1}]).json()["id"]
    api.post(f"/orders/{pedido_id}/pay", json={"payment_method": "card"})

    resposta = api.post(f"/orders/{pedido_id}/cancel")
    assert resposta.status_code == 409


def test_pedido_inexistente_retorna_404(api):
    assert api.get("/orders/999999").status_code == 404
    assert api.get("/orders/999999").json()["detail"] == "Pedido não encontrado"
