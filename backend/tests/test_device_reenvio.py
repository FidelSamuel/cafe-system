"""Tablet: reenviar sem duplicar, hora do pedido e nada de custos nas respostas."""
from datetime import datetime
from uuid import uuid4

import pytest


@pytest.fixture
def galao(conn):
    """Item feito na hora: 150 ml de leite, com custo conhecido."""
    leite = conn.execute(
        "INSERT INTO ingredient (name, unit, cost_per_unit) "
        "VALUES ('Leite do reenvio', 'ml', 0.0012) RETURNING id"
    ).fetchone()[0]
    item = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) "
        "VALUES ('Galão do reenvio', 1.40, 'on_demand') RETURNING id"
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) "
        "VALUES (%s, %s, 150)",
        (item, leite),
    )
    return item


def enviar(anon_api, headers, item, chave=None, quantidade=1):
    corpo = {"items": [{"menu_item_id": item, "quantity": quantidade}]}
    if chave is not None:
        corpo["client_key"] = str(chave)
    return anon_api.post("/device/orders", json=corpo, headers=headers)


def contar(conn, mesa):
    return conn.execute(
        "SELECT count(*) FROM customer_order WHERE table_number = %s", (mesa,)
    ).fetchone()[0]


def movimentos(conn, item):
    return conn.execute(
        "SELECT count(*) FROM stock_movement WHERE menu_item_id = %s", (item,)
    ).fetchone()[0]


# ---------- reenviar sem duplicar ----------

def test_reenviar_devolve_o_mesmo_pedido_sem_duplicar(anon_api, make_device, conn, galao):
    mesa, headers = make_device()
    chave = uuid4()
    primeira = enviar(anon_api, headers, galao, chave)
    segunda = enviar(anon_api, headers, galao, chave)
    assert primeira.status_code == 201
    assert segunda.status_code == 200
    assert segunda.json() == primeira.json()
    assert contar(conn, mesa) == 1
    assert movimentos(conn, galao) == 1


def test_codigos_diferentes_criam_pedidos_diferentes(anon_api, make_device, conn, galao):
    mesa, headers = make_device()
    assert enviar(anon_api, headers, galao, uuid4()).status_code == 201
    assert enviar(anon_api, headers, galao, uuid4()).status_code == 201
    assert contar(conn, mesa) == 2


def test_sem_codigo_continua_a_funcionar(anon_api, make_device, conn, galao):
    mesa, headers = make_device()
    assert enviar(anon_api, headers, galao).status_code == 201
    assert enviar(anon_api, headers, galao).status_code == 201
    assert contar(conn, mesa) == 2


def test_mesmo_codigo_noutra_mesa_nao_mostra_o_pedido_alheio(
    anon_api, make_device, conn, galao
):
    mesa_a, headers_a = make_device()
    mesa_b, headers_b = make_device()
    chave = uuid4()
    pedido_a = enviar(anon_api, headers_a, galao, chave).json()
    resposta = enviar(anon_api, headers_b, galao, chave)
    assert resposta.status_code == 201
    assert resposta.json()["id"] != pedido_a["id"]
    assert resposta.json()["table_number"] == mesa_b


def test_reenviar_no_limite_de_pedidos_nao_da_429(anon_api, make_device, conn, galao):
    mesa, headers = make_device()
    chaves = [uuid4() for _ in range(5)]
    for chave in chaves:
        assert enviar(anon_api, headers, galao, chave).status_code == 201
    assert enviar(anon_api, headers, galao, uuid4()).status_code == 429
    assert enviar(anon_api, headers, galao, chaves[0]).status_code == 200
    assert contar(conn, mesa) == 5


def test_reenviar_depois_de_o_item_esgotar_devolve_o_pedido(
    anon_api, make_device, conn, galao
):
    mesa, headers = make_device()
    chave = uuid4()
    primeira = enviar(anon_api, headers, galao, chave)
    conn.execute("UPDATE menu_item SET available = FALSE WHERE id = %s", (galao,))
    segunda = enviar(anon_api, headers, galao, chave)
    assert segunda.status_code == 200
    assert segunda.json()["id"] == primeira.json()["id"]


def test_reenviar_mostra_o_estado_atual(anon_api, make_device, conn, galao):
    _, headers = make_device()
    chave = uuid4()
    pedido = enviar(anon_api, headers, galao, chave).json()["id"]
    conn.execute(
        "UPDATE customer_order SET status = 'preparing' WHERE id = %s", (pedido,)
    )
    assert enviar(anon_api, headers, galao, chave).json()["status"] == "preparing"


def test_codigo_mal_formado_da_422(anon_api, make_device, conn, galao):
    mesa, headers = make_device()
    assert enviar(anon_api, headers, galao, "abc").status_code == 422
    assert contar(conn, mesa) == 0


def test_pedido_recusado_nao_gasta_o_codigo(anon_api, make_device, conn, galao):
    mesa, headers = make_device()
    chave = uuid4()
    conn.execute("UPDATE menu_item SET available = FALSE WHERE id = %s", (galao,))
    assert enviar(anon_api, headers, galao, chave).status_code == 409
    conn.execute("UPDATE menu_item SET available = TRUE WHERE id = %s", (galao,))
    assert enviar(anon_api, headers, galao, chave).status_code == 201
    assert contar(conn, mesa) == 1


# ---------- o que cada um pode ver ----------

CAMPOS_DO_TABLET = {
    "id", "order_number", "table_number", "status", "notes",
    "created_at", "total", "items",
}
CAMPOS_DO_ITEM = {"menu_item_id", "name", "quantity", "unit_price", "notes"}


def test_tablet_so_recebe_o_que_o_cliente_pode_ver(anon_api, make_device, galao):
    _, headers = make_device()
    criado = enviar(anon_api, headers, galao, uuid4()).json()
    listado = anon_api.get("/device/orders", headers=headers).json()[0]
    assert listado == criado
    assert set(criado) == CAMPOS_DO_TABLET
    assert set(criado["items"][0]) == CAMPOS_DO_ITEM


def test_balcao_nao_recebe_o_custo_em_nenhuma_rota_de_pedidos(
    anon_api, login_as, make_device, conn, galao
):
    mesa, _ = make_device()
    staff = login_as("staff")
    criado = anon_api.post(
        "/orders",
        json={"table_number": mesa, "items": [{"menu_item_id": galao, "quantity": 1}]},
        headers=staff,
    )
    assert criado.status_code == 201
    pedido = criado.json()["id"]
    respostas = [
        criado,
        anon_api.get(f"/orders/{pedido}", headers=staff),
        anon_api.get("/orders", params={"table_number": mesa}, headers=staff),
        anon_api.patch(
            f"/orders/{pedido}/status", json={"status": "preparing"}, headers=staff
        ),
        anon_api.post(
            f"/orders/{pedido}/pay", json={"payment_method": "cash"}, headers=staff
        ),
    ]
    for resposta in respostas:
        assert resposta.status_code in (200, 201)
        assert "Galão do reenvio" in resposta.text
        assert "unit_cost" not in resposta.text
    guardado = conn.execute(
        "SELECT unit_cost FROM order_item WHERE order_id = %s", (pedido,)
    ).fetchone()[0]
    assert guardado > 0


def test_a_hora_do_pedido_vem_com_fuso(anon_api, login_as, make_device, conn, galao):
    _, headers = make_device()
    do_tablet = enviar(anon_api, headers, galao, uuid4()).json()
    do_balcao = anon_api.get(
        f"/orders/{do_tablet['id']}", headers=login_as("staff")
    ).json()
    guardada = conn.execute(
        "SELECT created_at FROM customer_order WHERE id = %s", (do_tablet["id"],)
    ).fetchone()[0]
    for pedido in (do_tablet, do_balcao):
        hora = datetime.fromisoformat(pedido["created_at"])
        assert hora.tzinfo is not None
        assert hora == guardada
