"""Tablet: no máximo 5 pedidos por aceitar (pending) ao mesmo tempo por mesa."""

MENSAGEM = "Há demasiados pedidos a aguardar nesta mesa. Chame o empregado."


def item(conn):
    return conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES ('Cafe', 1.00, 'none') RETURNING id"
    ).fetchone()[0]


def pedir(anon_api, headers, item_id):
    return anon_api.post(
        "/device/orders",
        json={"items": [{"menu_item_id": item_id, "quantity": 1}]},
        headers=headers,
    )


def pedidos_da_mesa(conn, numero):
    return conn.execute(
        "SELECT count(*) FROM customer_order WHERE table_number = %s", (numero,)
    ).fetchone()[0]


def test_cinco_pedidos_passam_e_o_sexto_e_recusado(anon_api, make_device, conn):
    numero, headers = make_device()
    cafe = item(conn)
    for _ in range(5):
        assert pedir(anon_api, headers, cafe).status_code == 201
    r = pedir(anon_api, headers, cafe)
    assert r.status_code == 429
    assert r.json()["detail"] == MENSAGEM
    assert pedidos_da_mesa(conn, numero) == 5  # o sexto não ficou gravado


def test_quando_a_cozinha_aceita_um_pedido_abre_vaga(anon_api, make_device, conn):
    numero, headers = make_device()
    cafe = item(conn)
    primeiro = pedir(anon_api, headers, cafe).json()["id"]
    for _ in range(4):
        pedir(anon_api, headers, cafe)
    assert pedir(anon_api, headers, cafe).status_code == 429
    conn.execute("UPDATE customer_order SET status = 'preparing' WHERE id = %s", (primeiro,))
    assert pedir(anon_api, headers, cafe).status_code == 201
    assert pedidos_da_mesa(conn, numero) == 6


def test_pedidos_cancelados_e_pagos_nao_contam(anon_api, make_device, conn):
    numero, headers = make_device()
    cafe = item(conn)
    ids = [pedir(anon_api, headers, cafe).json()["id"] for _ in range(5)]
    conn.execute("UPDATE customer_order SET status = 'cancelled' WHERE id = %s", (ids[0],))
    conn.execute("UPDATE customer_order SET status = 'paid', payment_method = 'cash', paid_at = now() WHERE id = %s", (ids[1],))
    assert pedir(anon_api, headers, cafe).status_code == 201
    assert pedir(anon_api, headers, cafe).status_code == 201
    assert pedir(anon_api, headers, cafe).status_code == 429


def test_o_limite_e_por_mesa(anon_api, make_device, conn):
    _, h1 = make_device()
    _, h2 = make_device()
    cafe = item(conn)
    for _ in range(5):
        pedir(anon_api, h1, cafe)
    assert pedir(anon_api, h1, cafe).status_code == 429
    assert pedir(anon_api, h2, cafe).status_code == 201


def test_o_balcao_nao_tem_este_limite(anon_api, login_as, make_device, conn):
    numero, headers = make_device()
    cafe = item(conn)
    for _ in range(5):
        pedir(anon_api, headers, cafe)
    staff = login_as("staff")
    r = anon_api.post(
        "/orders",
        json={"table_number": numero, "items": [{"menu_item_id": cafe, "quantity": 1}]},
        headers=staff,
    )
    assert r.status_code == 201


def test_item_indisponivel_continua_a_dar_o_409_generico(anon_api, make_device, conn):
    _, headers = make_device()
    galao = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES ('Galao', 2.00, 'on_demand') RETURNING id"
    ).fetchone()[0]
    r = pedir(anon_api, headers, galao)
    assert r.status_code == 409
    assert r.json()["detail"] == "Item indisponível no momento"
