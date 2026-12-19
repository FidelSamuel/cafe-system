"""Decisão do dono: cancelar pedido já em preparo (gera desperdício) é só do admin.
O staff cancela pedidos ainda 'pending' (nada foi feito, o estoque volta)."""
from decimal import Decimal

import pytest


def preparar(conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (5)")
    farinha = conn.execute(
        "INSERT INTO ingredient (name, unit) VALUES ('Farinha', 'g') RETURNING id"
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO stock_movement (ingredient_id, type, quantity) VALUES (%s, 'entrada', 1000)",
        (farinha,),
    )
    galao = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES ('Galao', 2.00, 'on_demand') RETURNING id"
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) VALUES (%s, %s, 10)",
        (galao, farinha),
    )
    return farinha, galao


def fazer_pedido(anon_api, headers, galao):
    r = anon_api.post(
        "/orders",
        json={"table_number": 5, "items": [{"menu_item_id": galao, "quantity": 2}]},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def saldo(conn, ingrediente):
    return conn.execute("SELECT stock FROM ingredient WHERE id = %s", (ingrediente,)).fetchone()[0]


def contar_movimentos(conn, pedido):
    return conn.execute(
        "SELECT (SELECT count(*) FROM stock_movement WHERE order_id = %s) + "
        "(SELECT count(*) FROM item_stock_movement WHERE order_id = %s)",
        (pedido, pedido),
    ).fetchone()[0]


def test_staff_cancela_pedido_pendente(anon_api, login_as, conn):
    farinha, galao = preparar(conn)
    staff = login_as("staff")
    pedido = fazer_pedido(anon_api, staff, galao)
    r = anon_api.post(f"/orders/{pedido}/cancel", headers=staff)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    assert saldo(conn, farinha) == Decimal("1000")


@pytest.mark.parametrize("estados", [["preparing"], ["preparing", "ready"], ["preparing", "ready", "delivered"]])
def test_staff_nao_cancela_depois_do_preparo_e_nada_muda(anon_api, login_as, conn, estados):
    farinha, galao = preparar(conn)
    staff = login_as("staff")
    pedido = fazer_pedido(anon_api, staff, galao)
    for estado in estados:
        assert anon_api.patch(
            f"/orders/{pedido}/status", json={"status": estado}, headers=staff
        ).status_code == 200
    movimentos_antes = contar_movimentos(conn, pedido)

    r = anon_api.post(f"/orders/{pedido}/cancel", headers=staff)
    assert r.status_code == 403
    assert r.json()["detail"] == "Só o administrador pode cancelar pedido já em preparo"

    status = conn.execute("SELECT status FROM customer_order WHERE id = %s", (pedido,)).fetchone()[0]
    assert status == estados[-1]
    assert contar_movimentos(conn, pedido) == movimentos_antes
    assert saldo(conn, farinha) == Decimal("980")


def test_admin_cancela_depois_do_preparo_como_desperdicio(anon_api, login_as, conn):
    farinha, galao = preparar(conn)
    admin = login_as("admin")
    pedido = fazer_pedido(anon_api, admin, galao)
    assert anon_api.patch(
        f"/orders/{pedido}/status", json={"status": "preparing"}, headers=admin
    ).status_code == 200
    r = anon_api.post(f"/orders/{pedido}/cancel", headers=admin)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    assert saldo(conn, farinha) == Decimal("980")  # desperdício: não volta


def test_pedido_inexistente_continua_404_para_staff(anon_api, login_as):
    r = anon_api.post("/orders/999999/cancel", headers=login_as("staff"))
    assert r.status_code == 404
    assert r.json()["detail"] == "Pedido não encontrado"


def test_pedido_pago_continua_409_para_staff(anon_api, login_as, conn):
    _, galao = preparar(conn)
    staff = login_as("staff")
    pedido = fazer_pedido(anon_api, staff, galao)
    for estado in ["preparing", "ready", "delivered"]:
        anon_api.patch(f"/orders/{pedido}/status", json={"status": estado}, headers=staff)
    assert anon_api.post(
        f"/orders/{pedido}/pay", json={"payment_method": "cash"}, headers=staff
    ).status_code == 200
    r = anon_api.post(f"/orders/{pedido}/cancel", headers=staff)
    assert r.status_code == 409
    assert r.json()["detail"] == "Pedido pago não pode ser cancelado"
