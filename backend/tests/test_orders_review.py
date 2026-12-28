from decimal import Decimal

from tests.test_orders import (
    criar_item,
    criar_ingrediente,
    criar_mesa,
    criar_pedido,
    dar_entrada,
    definir_receita,
    estoque,
)


def novo_pedido(api, conn, modo="on_demand", preco="2.20"):
    criar_mesa(conn)
    item = criar_item(api, "Galao", preco, modo)
    return criar_pedido(api, itens=[{"menu_item_id": item, "quantity": 1}]).json()["id"]


def test_pagar_duas_vezes_retorna_409_e_nao_muda_o_metodo(api, conn):
    pedido = novo_pedido(api, conn, modo="none")
    api.post(f"/orders/{pedido}/pay", json={"payment_method": "mbway"})
    segunda = api.post(f"/orders/{pedido}/pay", json={"payment_method": "card"})
    assert segunda.status_code == 409
    assert api.get(f"/orders/{pedido}").json()["payment_method"] == "mbway"


def test_pagar_pedido_cancelado_retorna_409(api, conn):
    pedido = novo_pedido(api, conn, modo="none")
    api.post(f"/orders/{pedido}/cancel")
    resposta = api.post(f"/orders/{pedido}/pay", json={"payment_method": "cash"})
    assert resposta.status_code == 409


def test_avancar_pedido_cancelado_retorna_409(api, conn):
    pedido = novo_pedido(api, conn, modo="none")
    api.post(f"/orders/{pedido}/cancel")
    resposta = api.patch(f"/orders/{pedido}/status", json={"status": "preparing"})
    assert resposta.status_code == 409


def test_item_feito_na_hora_sem_receita_retorna_409(api, conn):
    criar_mesa(conn)
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    resposta = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 1}])
    assert resposta.status_code == 409
    assert "receita" in resposta.json()["detail"]


def test_item_indisponivel_retorna_409(api, conn):
    criar_mesa(conn)
    vinho = criar_item(api, "Vinho", "4.00", "none")
    conn.execute("UPDATE menu_item SET available = FALSE WHERE id = %s", (vinho,))
    resposta = criar_pedido(api, itens=[{"menu_item_id": vinho, "quantity": 1}])
    assert resposta.status_code == 409


def test_movimentos_de_ingredientes_sao_gravados_em_ordem_crescente(api, conn):
    criar_mesa(conn)
    ingrediente_a = criar_ingrediente(api, "Acucar")
    ingrediente_z = criar_ingrediente(api, "Zimbro")
    item_a = criar_item(api, "Doce", "1.00", "on_demand")
    item_z = criar_item(api, "Gin", "5.00", "on_demand")
    definir_receita(api, item_a, ingrediente_z, "10")
    definir_receita(api, item_z, ingrediente_a, "10")
    # o item cujo ingrediente tem o id MAIOR vem primeiro no pedido
    resposta = criar_pedido(
        api,
        itens=[
            {"menu_item_id": item_a, "quantity": 1},
            {"menu_item_id": item_z, "quantity": 1},
        ],
    )
    pedido = resposta.json()["id"]
    ordem = [
        r[0]
        for r in conn.execute(
            "SELECT ingredient_id FROM stock_movement WHERE order_id = %s ORDER BY id", (pedido,)
        ).fetchall()
    ]
    assert ordem == sorted(ordem)


def test_cancelar_pedido_misto_devolve_tudo_e_nao_devolve_duas_vezes(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    dar_entrada(api, farinha, "1000")
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    definir_receita(api, galao, farinha, "10")
    biscoito = criar_item(api, "Biscoito", "1.50", "batch")
    definir_receita(api, biscoito, farinha, "25")
    api.post(f"/menu-items/{biscoito}/production", json={"quantity": 10})
    vinho = criar_item(api, "Vinho", "4.00", "none")
    assert estoque(api, farinha) == Decimal("750")

    pedido = criar_pedido(
        api,
        itens=[
            {"menu_item_id": galao, "quantity": 2},
            {"menu_item_id": biscoito, "quantity": 3},
            {"menu_item_id": vinho, "quantity": 1},
        ],
    ).json()["id"]
    assert estoque(api, farinha) == Decimal("730")

    assert api.post(f"/orders/{pedido}/cancel").status_code == 200
    assert estoque(api, farinha) == Decimal("750")
    assert api.get(f"/menu-items/{biscoito}").json()["stock_quantity"] == 10

    assert api.post(f"/orders/{pedido}/cancel").status_code == 409
    assert estoque(api, farinha) == Decimal("750")


def test_pedido_guarda_o_preco_e_o_custo_do_momento(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    conn.execute("UPDATE ingredient SET cost_per_unit = 0.002 WHERE id = %s", (farinha,))
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    definir_receita(api, galao, farinha, "10")
    pedido = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 2}]).json()["id"]

    conn.execute("UPDATE menu_item SET price = 9.99 WHERE id = %s", (galao,))
    conn.execute("UPDATE ingredient SET cost_per_unit = 1 WHERE id = %s", (farinha,))

    corpo = api.get(f"/orders/{pedido}").json()
    assert Decimal(corpo["total"]) == Decimal("4.40")
    guardado = conn.execute(
        "SELECT unit_cost FROM order_item WHERE order_id = %s", (corpo["id"],)
    ).fetchone()[0]
    assert guardado == Decimal("0.02")


def test_pedido_com_estoque_insuficiente_deixa_o_saldo_negativo(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(api, "Farinha")
    dar_entrada(api, farinha, "5")
    galao = criar_item(api, "Galao", "2.20", "on_demand")
    definir_receita(api, galao, farinha, "10")
    resposta = criar_pedido(api, itens=[{"menu_item_id": galao, "quantity": 1}])
    assert resposta.status_code == 201
    assert estoque(api, farinha) == Decimal("-5")
