"""Balcão: receber a mesa inteira, listar os pedidos abertos e mensagens do pagamento."""
import threading

import pytest

from app.db import get_connection
from app.orders import OrderIn, criar_pedido

MESA = 71
OUTRA = 72


@pytest.fixture
def item(conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (%s), (%s)", (MESA, OUTRA))
    return conn.execute(
        "INSERT INTO menu_item (name_pt, price) VALUES ('Pastel de teste', 2.20) RETURNING id"
    ).fetchone()[0]


def pedir(api, item, quantidade=1, mesa=MESA, estado="delivered"):
    r = api.post(
        "/orders",
        json={"table_number": mesa, "items": [{"menu_item_id": item, "quantity": quantidade}]},
    )
    assert r.status_code == 201, r.text
    if estado != "pending":
        assert api.patch(f"/orders/{r.json()['id']}/status", json={"status": estado}).status_code == 200
    return r.json()["id"]


def pagar(api, total, mesa=MESA, metodo="card"):
    return api.post(
        f"/tables/{mesa}/pay", json={"payment_method": metodo, "expected_total": total}
    )


def estado(api, pedido_id):
    return api.get(f"/orders/{pedido_id}").json()["status"]


def test_paga_todos_os_pedidos_da_mesa_de_uma_vez(api, item):
    a, b = pedir(api, item, 1), pedir(api, item, 2)
    r = pagar(api, "6.60", metodo="mbway")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert set(corpo) == {"table_number", "payment_method", "total", "order_ids", "paid_at"}
    assert corpo["table_number"] == MESA
    assert corpo["payment_method"] == "mbway"
    assert corpo["total"] == "6.60"
    assert corpo["order_ids"] == [a, b]
    for pedido_id in (a, b):
        pedido = api.get(f"/orders/{pedido_id}").json()
        assert pedido["status"] == "paid"
        assert pedido["payment_method"] == "mbway"
        assert pedido["paid_at"] == corpo["paid_at"]


def test_nao_mexe_nos_pedidos_de_outra_mesa(api, item):
    pedir(api, item)
    alheio = pedir(api, item, mesa=OUTRA)
    assert pagar(api, "2.20").status_code == 200
    assert estado(api, alheio) == "delivered"


def test_ignora_pedidos_ja_pagos_e_cancelados(api, item):
    pago = pedir(api, item)
    api.post(f"/orders/{pago}/pay", json={"payment_method": "cash"})
    cancelado = pedir(api, item, estado="pending")
    api.post(f"/orders/{cancelado}/cancel")
    aberto = pedir(api, item, 3)
    r = pagar(api, "6.60")
    assert r.status_code == 200, r.text
    assert r.json()["order_ids"] == [aberto]
    assert api.get(f"/orders/{pago}").json()["payment_method"] == "cash"
    assert estado(api, cancelado) == "cancelled"


@pytest.mark.parametrize("por_entregar", ["pending", "preparing", "ready"])
def test_com_pedido_por_entregar_nao_paga_nada(api, item, por_entregar):
    entregue = pedir(api, item)
    outro = pedir(api, item, estado=por_entregar)
    r = pagar(api, "4.40")
    assert r.status_code == 409
    assert r.json()["detail"] == "Ainda há pedidos por entregar nesta mesa"
    assert estado(api, entregue) == "delivered"
    assert estado(api, outro) == por_entregar


def test_total_diferente_nao_paga_nada(api, item):
    a = pedir(api, item)
    b = pedir(api, item)  # chegou depois de o balcão abrir a conta de 2,20
    r = pagar(api, "2.20")
    assert r.status_code == 409
    assert r.json()["detail"] == "A conta mudou. Confirme o novo total."
    assert estado(api, a) == estado(api, b) == "delivered"


def test_segundo_toque_no_botao_da_409(api, item):
    pedir(api, item)
    assert pagar(api, "2.20").status_code == 200
    r = pagar(api, "2.20")
    assert r.status_code == 409
    assert r.json()["detail"] == "Esta mesa não tem nada por pagar"


def test_mesa_que_nao_existe_da_404(api):
    r = pagar(api, "1.00", mesa=9998)
    assert r.status_code == 404
    assert r.json()["detail"] == "Mesa não encontrada"


def test_mesa_desativada_ainda_pode_pagar(api, conn, item):
    pedir(api, item)
    conn.execute("UPDATE cafe_table SET active = FALSE WHERE number = %s", (MESA,))
    assert pagar(api, "2.20").status_code == 200


@pytest.mark.parametrize(
    "corpo",
    [
        {"payment_method": "card"},
        {"expected_total": "2.20"},
        {"payment_method": "cheque", "expected_total": "2.20"},
        {"payment_method": "card", "expected_total": "-1"},
        {"payment_method": "card", "expected_total": "2.201"},
    ],
)
def test_corpo_invalido_da_422(api, item, corpo):
    pedido_id = pedir(api, item)
    assert api.post(f"/tables/{MESA}/pay", json=corpo).status_code == 422
    assert estado(api, pedido_id) == "delivered"


def test_pagar_atende_a_chamada_da_conta_e_deixa_a_de_ajuda(api, item):
    pedir(api, item)
    for mesa, tipo in ((MESA, "bill"), (MESA, "assist"), (OUTRA, "bill")):
        assert api.post(f"/tables/{mesa}/calls", json={"kind": tipo}).status_code == 201
    assert pagar(api, "2.20").status_code == 200
    pendentes = {(c["table_number"], c["kind"]) for c in api.get("/calls").json()}
    assert (MESA, "bill") not in pendentes
    assert {(MESA, "assist"), (OUTRA, "bill")} <= pendentes


def test_pagamento_recusado_nao_atende_a_chamada(api, item):
    pedir(api, item)
    api.post(f"/tables/{MESA}/calls", json={"kind": "bill"})
    assert pagar(api, "9.99").status_code == 409
    assert (MESA, "bill") in {(c["table_number"], c["kind"]) for c in api.get("/calls").json()}


def test_only_open_mostra_so_o_que_falta_tratar(api, item):
    abertos = {pedir(api, item, estado=e) for e in ("pending", "preparing", "ready", "delivered")}
    pago = pedir(api, item)
    api.post(f"/orders/{pago}/pay", json={"payment_method": "cash"})
    cancelado = pedir(api, item, estado="pending")
    api.post(f"/orders/{cancelado}/cancel")
    da_mesa = {"table_number": MESA}
    ids = {p["id"] for p in api.get("/orders", params={**da_mesa, "only_open": True}).json()}
    assert ids == abertos
    todos = {p["id"] for p in api.get("/orders", params=da_mesa).json()}
    assert todos == abertos | {pago, cancelado}


def test_pagar_pedido_ja_pago_diz_porque(api, item):
    pedido_id = pedir(api, item)
    corpo = {"payment_method": "cash"}
    assert api.post(f"/orders/{pedido_id}/pay", json=corpo).status_code == 200
    r = api.post(f"/orders/{pedido_id}/pay", json=corpo)
    assert r.status_code == 409
    assert r.json()["detail"] == "Este pedido já foi pago"


def test_pagar_pedido_cancelado_diz_porque(api, item):
    pedido_id = pedir(api, item, estado="pending")
    api.post(f"/orders/{pedido_id}/cancel")
    r = api.post(f"/orders/{pedido_id}/pay", json={"payment_method": "cash"})
    assert r.status_code == 409
    assert r.json()["detail"] == "Este pedido foi cancelado"


def test_criar_pedido_trava_a_mesa_antes_dos_itens():
    """O tablet trava a mesa e depois os itens. O balcão tem de seguir a mesma ordem:
    com ordens trocadas, dois pedidos simultâneos ficariam à espera um do outro.

    Precisa de dados gravados (duas ligações não veem o que a outra não gravou),
    por isso não usa a fixture conn e limpa tudo no fim.
    """
    mesa = 9871
    preparo = get_connection()
    preparo.autocommit = True
    tablet = get_connection()
    balcao = get_connection()
    erros = []
    item_id = None
    try:
        preparo.execute("INSERT INTO cafe_table (number) VALUES (%s)", (mesa,))
        item_id = preparo.execute(
            "INSERT INTO menu_item (name_pt, price) VALUES ('Item da trava', 1) RETURNING id"
        ).fetchone()[0]
        pedido = OrderIn(table_number=mesa, items=[{"menu_item_id": item_id, "quantity": 1}])
        tablet.execute("SELECT 1 FROM cafe_table WHERE number = %s FOR UPDATE", (mesa,))

        def pedido_do_balcao():
            try:
                criar_pedido(pedido, balcao)
                balcao.commit()
            except Exception as erro:  # guardado para o teste principal o mostrar
                balcao.rollback()
                erros.append(erro)

        fio = threading.Thread(target=pedido_do_balcao)
        fio.start()
        fio.join(timeout=0.5)
        assert fio.is_alive(), "o balcão devia esperar pela mesa"
        # O item tem de continuar livre. NOWAIT dá erro na hora se o balcão já o travou.
        tablet.execute("SELECT 1 FROM menu_item WHERE id = %s FOR UPDATE NOWAIT", (item_id,))
        tablet.commit()
        fio.join(timeout=5)
        assert not fio.is_alive()
        assert erros == []
    finally:
        tablet.rollback()
        tablet.close()
        if "fio" in locals():
            fio.join(timeout=5)
        balcao.close()
        preparo.execute("DELETE FROM customer_order WHERE table_number = %s", (mesa,))
        if item_id is not None:
            preparo.execute("DELETE FROM menu_item WHERE id = %s", (item_id,))
        preparo.execute("DELETE FROM cafe_table WHERE number = %s", (mesa,))
        preparo.close()
