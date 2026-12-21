from decimal import Decimal


# ---------- preparação direta no banco (este arquivo não depende de outras rotas) ----------

def criar_mesa(conn, numero=5):
    conn.execute("INSERT INTO cafe_table (number) VALUES (%s)", (numero,))
    return numero


def criar_ingrediente(conn, nome, estoque_inicial=0):
    ingrediente = conn.execute(
        "INSERT INTO ingredient (name, unit) VALUES (%s, 'g') RETURNING id", (nome,)
    ).fetchone()[0]
    if estoque_inicial:
        conn.execute(
            "INSERT INTO stock_movement (ingredient_id, type, quantity) VALUES (%s, 'entrada', %s)",
            (ingrediente, estoque_inicial),
        )
    return ingrediente


def criar_item(conn, nome, modo, receita=(), unidades_prontas=0):
    item = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES (%s, 2.00, %s) RETURNING id",
        (nome, modo),
    ).fetchone()[0]
    for ingrediente, quantidade in receita:
        conn.execute(
            "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) VALUES (%s, %s, %s)",
            (item, ingrediente, quantidade),
        )
    if unidades_prontas:
        conn.execute(
            "INSERT INTO item_stock_movement (menu_item_id, type, quantity) VALUES (%s, 'producao', %s)",
            (item, unidades_prontas),
        )
    return item


def saldo(conn, ingrediente):
    return conn.execute("SELECT stock FROM ingredient WHERE id = %s", (ingrediente,)).fetchone()[0]


def unidades(conn, item):
    return conn.execute("SELECT stock_quantity FROM menu_item WHERE id = %s", (item,)).fetchone()[0]


def movimentos_de_ingredientes(conn, pedido):
    rows = conn.execute(
        "SELECT type, quantity FROM stock_movement WHERE order_id = %s ORDER BY id", (pedido,)
    ).fetchall()
    return [(tipo, quantidade) for tipo, quantidade in rows]


def movimentos_de_unidades(conn, pedido):
    rows = conn.execute(
        "SELECT type, quantity FROM item_stock_movement WHERE order_id = %s ORDER BY id", (pedido,)
    ).fetchall()
    return [(tipo, quantidade) for tipo, quantidade in rows]


def fazer_pedido(api, itens, mesa=5):
    resposta = api.post("/orders", json={"table_number": mesa, "items": itens})
    assert resposta.status_code == 201
    return resposta.json()["id"]


def avancar(api, pedido, estado):
    assert api.patch(f"/orders/{pedido}/status", json={"status": estado}).status_code == 200


def cenario_galao(api, conn):
    """Farinha com 1000 g; galão (receita: 10 g de farinha); pedido de 2 galões = 20 g."""
    criar_mesa(conn)
    farinha = criar_ingrediente(conn, "Farinha", 1000)
    galao = criar_item(conn, "Galao", "on_demand", receita=[(farinha, 10)])
    pedido = fazer_pedido(api, [{"menu_item_id": galao, "quantity": 2}])
    assert saldo(conn, farinha) == Decimal("980")
    return farinha, galao, pedido


# ---------- cancelar ANTES do preparo continua devolvendo o estoque ----------

def test_cancelar_pedido_pendente_devolve_o_estoque(api, conn):
    farinha, galao, pedido = cenario_galao(api, conn)

    resposta = api.post(f"/orders/{pedido}/cancel")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelled"
    assert resposta.json()["stock_deducted"] is False
    assert saldo(conn, farinha) == Decimal("1000")
    assert movimentos_de_ingredientes(conn, pedido) == [
        ("venda", Decimal("-20")),
        ("ajuste", Decimal("20")),
    ]


# ---------- cancelar DEPOIS de feito vira desperdício ----------

def test_cancelar_em_preparo_vira_desperdicio_e_nao_devolve(api, conn):
    farinha, galao, pedido = cenario_galao(api, conn)
    avancar(api, pedido, "preparing")

    resposta = api.post(f"/orders/{pedido}/cancel")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelled"
    assert resposta.json()["stock_deducted"] is True
    assert saldo(conn, farinha) == Decimal("980")
    assert movimentos_de_ingredientes(conn, pedido) == [
        ("venda", Decimal("-20")),
        ("ajuste", Decimal("20")),
        ("desperdicio", Decimal("-20")),
    ]


def test_cancelar_pedido_pronto_vira_desperdicio(api, conn):
    farinha, galao, pedido = cenario_galao(api, conn)
    avancar(api, pedido, "ready")
    assert api.post(f"/orders/{pedido}/cancel").status_code == 200
    assert saldo(conn, farinha) == Decimal("980")
    assert movimentos_de_ingredientes(conn, pedido)[-1] == ("desperdicio", Decimal("-20"))


def test_cancelar_pedido_entregue_vira_desperdicio(api, conn):
    farinha, galao, pedido = cenario_galao(api, conn)
    avancar(api, pedido, "delivered")
    resposta = api.post(f"/orders/{pedido}/cancel")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelled"
    assert saldo(conn, farinha) == Decimal("980")
    assert movimentos_de_ingredientes(conn, pedido)[-1] == ("desperdicio", Decimal("-20"))


def test_desperdicio_guarda_a_ligacao_com_o_pedido_e_o_item(api, conn):
    farinha, galao, pedido = cenario_galao(api, conn)
    avancar(api, pedido, "preparing")
    api.post(f"/orders/{pedido}/cancel")
    linha = conn.execute(
        "SELECT ingredient_id, order_id, menu_item_id FROM stock_movement "
        "WHERE type = 'desperdicio' AND order_id = %s",
        (pedido,),
    ).fetchone()
    assert linha == (farinha, pedido, galao)


def test_desperdicio_de_item_em_lote_nao_devolve_as_unidades(api, conn):
    criar_mesa(conn)
    manteiga = criar_ingrediente(conn, "Manteiga")
    biscoito = criar_item(conn, "Biscoito", "batch", receita=[(manteiga, 5)], unidades_prontas=20)
    pedido = fazer_pedido(api, [{"menu_item_id": biscoito, "quantity": 3}])
    assert unidades(conn, biscoito) == 17
    avancar(api, pedido, "preparing")

    resposta = api.post(f"/orders/{pedido}/cancel")

    assert resposta.status_code == 200
    assert unidades(conn, biscoito) == 17
    assert movimentos_de_unidades(conn, pedido) == [("venda", -3), ("ajuste", 3), ("desperdicio", -3)]


def test_pedido_misto_cancelado_depois_do_preparo(api, conn):
    criar_mesa(conn)
    farinha = criar_ingrediente(conn, "Farinha", 1000)
    galao = criar_item(conn, "Galao", "on_demand", receita=[(farinha, 10)])
    manteiga = criar_ingrediente(conn, "Manteiga")
    biscoito = criar_item(conn, "Biscoito", "batch", receita=[(manteiga, 5)], unidades_prontas=20)
    vinho = criar_item(conn, "Vinho", "none")
    pedido = fazer_pedido(
        api,
        [
            {"menu_item_id": galao, "quantity": 2},
            {"menu_item_id": biscoito, "quantity": 3},
            {"menu_item_id": vinho, "quantity": 1},
        ],
    )
    avancar(api, pedido, "ready")

    assert api.post(f"/orders/{pedido}/cancel").status_code == 200

    assert saldo(conn, farinha) == Decimal("980")
    assert unidades(conn, biscoito) == 17
    desperdicios = [m for m in movimentos_de_ingredientes(conn, pedido) if m[0] == "desperdicio"]
    assert desperdicios == [("desperdicio", Decimal("-20"))]
    # o item "none" não gera nenhum movimento
    assert conn.execute(
        "SELECT count(*) FROM stock_movement WHERE menu_item_id = %s", (vinho,)
    ).fetchone()[0] == 0


# ---------- o que não pode mudar ----------

def test_cancelar_duas_vezes_nao_gera_desperdicio_duplicado(api, conn):
    farinha, galao, pedido = cenario_galao(api, conn)
    avancar(api, pedido, "preparing")
    api.post(f"/orders/{pedido}/cancel")
    antes = movimentos_de_ingredientes(conn, pedido)

    segunda = api.post(f"/orders/{pedido}/cancel")

    assert segunda.status_code == 409
    assert movimentos_de_ingredientes(conn, pedido) == antes
    assert saldo(conn, farinha) == Decimal("980")


def test_pedido_pago_continua_sem_poder_ser_cancelado(api, conn):
    farinha, galao, pedido = cenario_galao(api, conn)
    api.post(f"/orders/{pedido}/pay", json={"payment_method": "card"})
    resposta = api.post(f"/orders/{pedido}/cancel")
    assert resposta.status_code == 409
    assert saldo(conn, farinha) == Decimal("980")
