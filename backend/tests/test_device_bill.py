"""Conta da mesa: quanto o cliente deve pagar (soma dos pedidos abertos da mesa)."""
from decimal import Decimal


def criar_itens(conn):
    cafe = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES ('Cafe', 1.00, 'none') RETURNING id"
    ).fetchone()[0]
    bolo = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES ('Bolo', 2.50, 'none') RETURNING id"
    ).fetchone()[0]
    return cafe, bolo


def pedir(anon_api, headers, item, quantidade):
    r = anon_api.post(
        "/device/orders",
        json={"items": [{"menu_item_id": item, "quantity": quantidade}]},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def conta(anon_api, headers):
    r = anon_api.get("/device/bill", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_mesa_sem_pedidos_deve_zero(anon_api, make_device):
    numero, headers = make_device()
    corpo = conta(anon_api, headers)
    assert set(corpo) == {"table_number", "total_due", "open_orders"}
    assert corpo["table_number"] == numero
    assert Decimal(corpo["total_due"]) == Decimal("0")
    assert corpo["open_orders"] == 0


def test_conta_soma_todos_os_pedidos_abertos(anon_api, make_device, conn):
    cafe, bolo = criar_itens(conn)
    _, headers = make_device()
    pedir(anon_api, headers, cafe, 2)   # 2,00
    pedir(anon_api, headers, bolo, 1)   # 2,50
    corpo = conta(anon_api, headers)
    assert Decimal(corpo["total_due"]) == Decimal("4.50")
    assert corpo["open_orders"] == 2


def test_conta_inclui_pedido_ja_entregue_mas_nao_pago(anon_api, make_device, conn):
    cafe, _ = criar_itens(conn)
    _, headers = make_device()
    p = pedir(anon_api, headers, cafe, 3)
    conn.execute("UPDATE customer_order SET status = 'delivered' WHERE id = %s", (p,))
    assert Decimal(conta(anon_api, headers)["total_due"]) == Decimal("3.00")


def test_pedido_cancelado_nao_entra_na_conta(anon_api, make_device, conn):
    cafe, bolo = criar_itens(conn)
    _, headers = make_device()
    p1 = pedir(anon_api, headers, cafe, 2)
    pedir(anon_api, headers, bolo, 1)
    conn.execute("UPDATE customer_order SET status = 'cancelled' WHERE id = %s", (p1,))
    corpo = conta(anon_api, headers)
    assert Decimal(corpo["total_due"]) == Decimal("2.50")
    assert corpo["open_orders"] == 1


def test_depois_de_pago_a_conta_zera_para_o_proximo_cliente(anon_api, make_device, conn):
    cafe, bolo = criar_itens(conn)
    _, headers = make_device()
    p1 = pedir(anon_api, headers, cafe, 2)
    p2 = pedir(anon_api, headers, bolo, 1)
    conn.execute("UPDATE customer_order SET status = 'paid', payment_method = 'cash', paid_at = now() WHERE id IN (%s, %s)", (p1, p2))
    corpo = conta(anon_api, headers)
    assert Decimal(corpo["total_due"]) == Decimal("0")
    assert corpo["open_orders"] == 0
    assert anon_api.get("/device/orders", headers=headers).json() == []


def test_conta_so_conta_a_propria_mesa(anon_api, make_device, conn):
    cafe, bolo = criar_itens(conn)
    _, h1 = make_device()
    _, h2 = make_device()
    pedir(anon_api, h1, cafe, 1)
    pedir(anon_api, h2, bolo, 4)  # 10,00 na outra mesa
    assert Decimal(conta(anon_api, h1)["total_due"]) == Decimal("1.00")
    assert Decimal(conta(anon_api, h2)["total_due"]) == Decimal("10.00")


def test_conta_usa_o_preco_do_momento_do_pedido(anon_api, make_device, conn):
    cafe, _ = criar_itens(conn)
    _, headers = make_device()
    pedir(anon_api, headers, cafe, 2)
    conn.execute("UPDATE menu_item SET price = 9.99 WHERE id = %s", (cafe,))
    assert Decimal(conta(anon_api, headers)["total_due"]) == Decimal("2.00")
