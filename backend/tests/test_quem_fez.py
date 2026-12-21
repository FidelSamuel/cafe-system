"""Cada movimento de estoque guarda QUEM o fez (created_by).

Tablet da mesa não tem conta: o movimento fica com created_by vazio (NULL).
"""


def criar_mesa(conn, numero=5):
    conn.execute("INSERT INTO cafe_table (number) VALUES (%s)", (numero,))
    return numero


def criar_ingrediente(conn, nome="Cafe", estoque=1000):
    ingrediente = conn.execute(
        "INSERT INTO ingredient (name, unit) VALUES (%s, 'g') RETURNING id", (nome,)
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO stock_movement (ingredient_id, type, quantity) VALUES (%s, 'entrada', %s)",
        (ingrediente, estoque),
    )
    return ingrediente


def item_na_hora(conn, nome="Galao"):
    ingrediente = criar_ingrediente(conn, f"Cafe do {nome}")
    item = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES (%s, 2.00, 'on_demand') RETURNING id",
        (nome,),
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) VALUES (%s, %s, 9)",
        (item, ingrediente),
    )
    return item


def item_em_lote(conn, nome="Biscoito", prontas=10):
    ingrediente = criar_ingrediente(conn, f"Farinha do {nome}")
    item = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES (%s, 1.50, 'batch') RETURNING id",
        (nome,),
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) VALUES (%s, %s, 25)",
        (item, ingrediente),
    )
    if prontas:
        conn.execute(
            "INSERT INTO item_stock_movement (menu_item_id, type, quantity) VALUES (%s, 'producao', %s)",
            (item, prontas),
        )
    return item


def quem(conn, tabela, **filtro):
    """created_by de todos os movimentos que casam com o filtro, como lista ordenada."""
    onde = " AND ".join(f"{coluna} = %s" for coluna in filtro)
    rows = conn.execute(
        f"SELECT type, created_by FROM {tabela} WHERE {onde} ORDER BY id", list(filtro.values())
    ).fetchall()
    return [(tipo, autor) for tipo, autor in rows]


def meu_id(api, headers):
    return api.get("/auth/me", headers=headers).json()["id"]


def pedir_no_balcao(api, headers, mesa, item, quantidade=1):
    resposta = api.post(
        "/orders",
        json={"table_number": mesa, "items": [{"menu_item_id": item, "quantity": quantidade}]},
        headers=headers,
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()["id"]


# ---------------- venda ----------------

def test_pedido_do_balcao_grava_quem_lancou_nos_dois_tipos_de_estoque(anon_api, login_as, conn):
    mesa = criar_mesa(conn)
    na_hora = item_na_hora(conn)
    em_lote = item_em_lote(conn)
    staff = login_as("staff")
    pedido = pedir_no_balcao(anon_api, staff, mesa, na_hora)
    pedido2 = pedir_no_balcao(anon_api, staff, mesa, em_lote)
    eu = meu_id(anon_api, staff)
    assert quem(conn, "stock_movement", order_id=pedido, type="venda") == [("venda", eu)]
    assert quem(conn, "item_stock_movement", order_id=pedido2, type="venda") == [("venda", eu)]


def test_pedido_do_tablet_fica_sem_autor(anon_api, make_device, conn):
    numero, headers = make_device()
    na_hora = item_na_hora(conn)
    em_lote = item_em_lote(conn)
    for item in (na_hora, em_lote):
        resposta = anon_api.post(
            "/device/orders", json={"items": [{"menu_item_id": item, "quantity": 1}]}, headers=headers
        )
        assert resposta.status_code == 201, resposta.text
    assert conn.execute("SELECT count(*) FROM stock_movement WHERE type = 'venda'").fetchone()[0] >= 1
    assert conn.execute(
        "SELECT count(*) FROM stock_movement WHERE type = 'venda' AND created_by IS NOT NULL"
    ).fetchone()[0] == 0
    assert conn.execute(
        "SELECT count(*) FROM item_stock_movement WHERE type = 'venda' AND created_by IS NOT NULL"
    ).fetchone()[0] == 0


# ---------------- cancelamento ----------------

def test_cancelar_antes_do_preparo_grava_quem_cancelou(anon_api, login_as, conn):
    mesa = criar_mesa(conn)
    na_hora = item_na_hora(conn)
    em_lote = item_em_lote(conn)
    staff = login_as("staff")
    pedido = pedir_no_balcao(anon_api, staff, mesa, na_hora)
    pedido2 = pedir_no_balcao(anon_api, staff, mesa, em_lote)
    outro_staff = login_as("staff")  # quem cancela não é quem lançou
    assert anon_api.post(f"/orders/{pedido}/cancel", headers=outro_staff).status_code == 200
    assert anon_api.post(f"/orders/{pedido2}/cancel", headers=outro_staff).status_code == 200
    quem_cancelou = meu_id(anon_api, outro_staff)
    quem_lancou = meu_id(anon_api, staff)
    assert quem(conn, "stock_movement", order_id=pedido) == [("venda", quem_lancou), ("ajuste", quem_cancelou)]
    assert quem(conn, "item_stock_movement", order_id=pedido2) == [("venda", quem_lancou), ("ajuste", quem_cancelou)]


def test_cancelar_depois_do_preparo_grava_o_admin_no_desperdicio(anon_api, login_as, conn):
    mesa = criar_mesa(conn)
    na_hora = item_na_hora(conn)
    em_lote = item_em_lote(conn)
    staff = login_as("staff")
    admin = login_as("admin")
    pedido = pedir_no_balcao(anon_api, staff, mesa, na_hora)
    pedido2 = pedir_no_balcao(anon_api, staff, mesa, em_lote)
    for p in (pedido, pedido2):
        assert anon_api.patch(f"/orders/{p}/status", json={"status": "preparing"}, headers=staff).status_code == 200
        assert anon_api.post(f"/orders/{p}/cancel", headers=admin).status_code == 200
    eu_admin = meu_id(anon_api, admin)
    quem_lancou = meu_id(anon_api, staff)
    assert quem(conn, "stock_movement", order_id=pedido) == [
        ("venda", quem_lancou), ("ajuste", eu_admin), ("desperdicio", eu_admin),
    ]
    assert quem(conn, "item_stock_movement", order_id=pedido2) == [
        ("venda", quem_lancou), ("ajuste", eu_admin), ("desperdicio", eu_admin),
    ]


# ---------------- entrada de estoque e produção ----------------

def test_entrada_de_estoque_grava_o_admin(anon_api, login_as, conn):
    ingrediente = conn.execute(
        "INSERT INTO ingredient (name, unit) VALUES ('Leite', 'ml') RETURNING id"
    ).fetchone()[0]
    admin = login_as("admin")
    resposta = anon_api.post(
        f"/ingredients/{ingrediente}/entries", json={"quantity": "500"}, headers=admin
    )
    assert resposta.status_code == 201, resposta.text
    assert quem(conn, "stock_movement", ingredient_id=ingrediente) == [("entrada", meu_id(anon_api, admin))]


def test_producao_em_lote_grava_o_admin_nos_dois_movimentos(anon_api, login_as, conn):
    biscoito = item_em_lote(conn, prontas=0)
    admin = login_as("admin")
    resposta = anon_api.post(f"/menu-items/{biscoito}/production", json={"quantity": 4}, headers=admin)
    assert resposta.status_code == 201, resposta.text
    eu = meu_id(anon_api, admin)
    assert quem(conn, "item_stock_movement", menu_item_id=biscoito) == [("producao", eu)]
    assert quem(conn, "stock_movement", menu_item_id=biscoito, type="producao") == [("producao", eu)]
