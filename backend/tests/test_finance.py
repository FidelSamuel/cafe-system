"""Finanças: custo dos ingredientes, faturação por dia, margem bruta e resumo do período."""
from decimal import Decimal


# ---------------- preparação direta no banco ----------------

def ingrediente(conn, nome, custo="0"):
    return conn.execute(
        "INSERT INTO ingredient (name, unit, cost_per_unit) VALUES (%s, 'g', %s) RETURNING id", (nome, custo)
    ).fetchone()[0]


def item(conn, nome, preco, modo="none", receita=(), ativo=True):
    novo = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode, active) VALUES (%s, %s, %s, %s) RETURNING id",
        (nome, preco, modo, ativo),
    ).fetchone()[0]
    for ing, qtd in receita:
        conn.execute(
            "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) VALUES (%s, %s, %s)", (novo, ing, qtd)
        )
    return novo


def pedido_pago(api, conn, itens, pago_em, mesa=9, metodo="cash"):
    """Cria o pedido pela API, paga-o e põe o pagamento na hora pedida (texto com fuso)."""
    if conn.execute("SELECT 1 FROM cafe_table WHERE number = %s", (mesa,)).fetchone() is None:
        conn.execute("INSERT INTO cafe_table (number) VALUES (%s)", (mesa,))
    r = api.post("/orders", json={"table_number": mesa, "items": [{"menu_item_id": i, "quantity": q} for i, q in itens]})
    assert r.status_code == 201, r.text
    pedido = r.json()["id"]
    assert api.post(f"/orders/{pedido}/pay", json={"payment_method": metodo}).status_code == 200
    conn.execute("UPDATE customer_order SET paid_at = %s WHERE id = %s", (pago_em, pedido))
    return pedido


def despesa(conn, valor, dia):
    conn.execute("INSERT INTO expense (description, amount, expense_date) VALUES ('X', %s, %s)", (valor, dia))


# ---------------- custo do ingrediente = último preço pago ----------------

def custo(conn, ing):
    return conn.execute("SELECT cost_per_unit FROM ingredient WHERE id = %s", (ing,)).fetchone()[0]


def test_entrada_com_preco_vira_o_custo_do_ingrediente(api, conn):
    leite = ingrediente(conn, "Leite")
    api.post(f"/ingredients/{leite}/entries", json={"quantity": "1000", "unit_cost": "0.0010"})
    assert custo(conn, leite) == Decimal("0.0010")
    api.post(f"/ingredients/{leite}/entries", json={"quantity": "1000", "unit_cost": "0.0013"})
    assert custo(conn, leite) == Decimal("0.0013")  # o último preço, não a média


def test_entrada_sem_preco_nao_mexe_no_custo(api, conn):
    leite = ingrediente(conn, "Leite", "0.0010")
    r = api.post(f"/ingredients/{leite}/entries", json={"quantity": "500"})
    assert r.status_code == 201
    assert custo(conn, leite) == Decimal("0.0010")


def test_custo_de_um_ingrediente_nao_muda_o_de_outro(api, conn):
    leite = ingrediente(conn, "Leite", "0.0010")
    cafe = ingrediente(conn, "Cafe", "0.0200")
    api.post(f"/ingredients/{leite}/entries", json={"quantity": "1", "unit_cost": "0.0050"})
    assert custo(conn, cafe) == Decimal("0.0200")


def test_o_custo_novo_entra_no_pedido_seguinte(api, conn):
    cafe = ingrediente(conn, "Cafe")
    galao = item(conn, "Galao", "2.00", "on_demand", [(cafe, 10)])
    api.post(f"/ingredients/{cafe}/entries", json={"quantity": "1000", "unit_cost": "0.0200"})
    conn.execute("INSERT INTO cafe_table (number) VALUES (3)")
    r = api.post("/orders", json={"table_number": 3, "items": [{"menu_item_id": galao, "quantity": 1}]})
    linha = conn.execute("SELECT unit_cost FROM order_item WHERE order_id = %s", (r.json()["id"],)).fetchone()[0]
    assert linha == Decimal("0.2000")  # 10 g x 0,02 €


# ---------------- faturação por dia ----------------

def test_faturacao_por_dia_no_fuso_de_lisboa(api, conn):
    agua = item(conn, "Agua", "1.50")
    vinho = item(conn, "Vinho", "4.00")
    pedido_pago(api, conn, [(agua, 2)], "2026-03-10 10:00+00")           # 3,00 no dia 10
    pedido_pago(api, conn, [(vinho, 1)], "2026-03-10 22:30+00")          # 4,00 no dia 10 (22h30 em Lisboa)
    pedido_pago(api, conn, [(vinho, 2), (agua, 1)], "2026-03-12 09:00+00")  # 9,50 no dia 12
    r = api.get("/finance/daily-revenue", params={"start": "2026-03-01", "end": "2026-03-31"})
    assert r.status_code == 200
    dias = [(d["day"], d["orders"], Decimal(d["revenue"])) for d in r.json()]
    assert dias == [("2026-03-10", 2, Decimal("7.00")), ("2026-03-12", 1, Decimal("9.50"))]


def test_pagamento_depois_da_meia_noite_de_lisboa_conta_no_dia_seguinte(api, conn):
    agua = item(conn, "Agua", "1.50")
    # 23h30 UTC em julho = 00h30 do dia seguinte em Lisboa (horário de verão, UTC+1)
    pedido_pago(api, conn, [(agua, 1)], "2026-07-14 23:30+00")
    dias = api.get("/finance/daily-revenue", params={"start": "2026-07-14", "end": "2026-07-15"}).json()
    assert [d["day"] for d in dias] == ["2026-07-15"]


def test_so_pedidos_pagos_e_dentro_do_periodo_contam(api, conn):
    agua = item(conn, "Agua", "1.50")
    conn.execute("INSERT INTO cafe_table (number) VALUES (9)")
    api.post("/orders", json={"table_number": 9, "items": [{"menu_item_id": agua, "quantity": 5}]})  # aberto
    pedido_pago(api, conn, [(agua, 1)], "2026-02-28 12:00+00")  # fora do período
    pedido_pago(api, conn, [(agua, 1)], "2026-03-01 12:00+00")  # primeiro dia: conta
    pedido_pago(api, conn, [(agua, 1)], "2026-03-31 12:00+00")  # último dia: conta
    dias = api.get("/finance/daily-revenue", params={"start": "2026-03-01", "end": "2026-03-31"}).json()
    assert [d["day"] for d in dias] == ["2026-03-01", "2026-03-31"]


def test_periodo_invalido_da_422(api):
    ao_contrario = api.get("/finance/daily-revenue", params={"start": "2026-04-01", "end": "2026-03-01"})
    assert ao_contrario.status_code == 422
    assert ao_contrario.json()["detail"] == "O início do período é depois do fim"
    longo = api.get("/finance/daily-revenue", params={"start": "2025-01-01", "end": "2026-01-02"})
    assert longo.status_code == 422
    assert longo.json()["detail"] == "O período máximo é de 366 dias"
    um_ano = api.get("/finance/daily-revenue", params={"start": "2024-01-01", "end": "2024-12-31"})  # 366 dias
    assert um_ano.status_code == 200
    assert api.get("/finance/daily-revenue").status_code == 422  # início e fim obrigatórios


# ---------------- margem bruta por item ----------------

def test_margem_bruta_usa_o_custo_da_receita(api, conn):
    cafe = ingrediente(conn, "Cafe", "0.0200")
    leite = ingrediente(conn, "Leite", "0.0010")
    item(conn, "Galao", "2.20", "on_demand", [(cafe, 9), (leite, 150)])  # custo 0,18 + 0,15 = 0,33
    m = api.get("/finance/margins").json()[0]
    assert m["name_pt"] == "Galao"
    assert Decimal(m["price"]) == Decimal("2.20")
    assert Decimal(m["recipe_cost"]) == Decimal("0.33")
    assert Decimal(m["gross_margin"]) == Decimal("1.87")
    assert m["missing_recipe"] is False


def test_margem_avisa_item_sem_receita_e_ignora_arquivados(api, conn):
    item(conn, "B sem receita", "3.00", "batch")
    item(conn, "C vinho", "4.00", "none")
    item(conn, "A arquivado", "1.00", "none", ativo=False)
    margens = {m["name_pt"]: m for m in api.get("/finance/margins").json()}
    assert list(margens) == ["B sem receita", "C vinho"]  # ordem alfabética, sem o arquivado
    assert margens["B sem receita"]["missing_recipe"] is True
    assert margens["C vinho"]["missing_recipe"] is False
    assert margens["C vinho"]["stock_mode"] == "none"


# ---------------- resumo do período ----------------

def test_resumo_faturacao_menos_despesas(api, conn):
    vinho = item(conn, "Vinho", "4.00")
    pedido_pago(api, conn, [(vinho, 3)], "2026-03-10 12:00+00")  # 12,00
    pedido_pago(api, conn, [(vinho, 1)], "2026-03-20 12:00+00")  # 4,00
    pedido_pago(api, conn, [(vinho, 9)], "2026-04-01 12:00+00")  # fora
    despesa(conn, "5.50", "2026-03-01")
    despesa(conn, "2.00", "2026-03-31")
    despesa(conn, "100.00", "2026-04-01")  # fora
    r = api.get("/finance/summary", params={"start": "2026-03-01", "end": "2026-03-31"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["start"] == "2026-03-01" and corpo["end"] == "2026-03-31"
    assert corpo["orders"] == 2
    assert Decimal(corpo["revenue"]) == Decimal("16.00")
    assert Decimal(corpo["expenses"]) == Decimal("7.50")
    assert Decimal(corpo["result"]) == Decimal("8.50")


def test_resumo_de_periodo_vazio_da_zeros(api):
    corpo = api.get("/finance/summary", params={"start": "2026-03-01", "end": "2026-03-31"}).json()
    assert corpo["orders"] == 0
    assert Decimal(corpo["revenue"]) == Decimal(corpo["expenses"]) == Decimal(corpo["result"]) == 0


def test_resultado_pode_ser_negativo(api, conn):
    despesa(conn, "850.00", "2026-03-01")
    corpo = api.get("/finance/summary", params={"start": "2026-03-01", "end": "2026-03-31"}).json()
    assert Decimal(corpo["result"]) == Decimal("-850.00")


def test_resumo_recusa_periodo_invalido(api):
    r = api.get("/finance/summary", params={"start": "2026-04-01", "end": "2026-03-01"})
    assert r.status_code == 422
    assert r.json()["detail"] == "O início do período é depois do fim"


def test_balcao_nao_ve_financas(anon_api, login_as):
    staff = login_as("staff")
    periodo = {"start": "2026-03-01", "end": "2026-03-31"}
    for caminho in ("/finance/daily-revenue", "/finance/summary"):
        assert anon_api.get(caminho, params=periodo, headers=staff).status_code == 403
    assert anon_api.get("/finance/margins", headers=staff).status_code == 403
