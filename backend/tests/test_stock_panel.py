"""Painel do stock: compras, contagens, receitas "dá para N" e fornadas."""
from decimal import Decimal

import pytest


@pytest.fixture
def leite(api):
    r = api.post("/ingredients", json={"name": "Leite T", "unit": "ml", "min_stock": "5000"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


@pytest.fixture
def farinha(api):
    return api.post("/ingredients", json={"name": "Farinha T", "unit": "g"}).json()["id"]


@pytest.fixture
def bola(api):
    return api.post(
        "/menu-items", json={"name_pt": "Bola T", "price": "1.60", "stock_mode": "batch"}
    ).json()["id"]


def comprar(api, ingrediente, **corpo):
    return api.post(f"/ingredients/{ingrediente}/entries", json=corpo)


def ver(api, ingrediente):
    return api.get(f"/ingredients/{ingrediente}").json()


def despesas(conn):
    return conn.execute("SELECT description, amount, category, created_by IS NOT NULL FROM expense").fetchall()


# ---------- ingredientes ----------

def test_ingrediente_novo_sem_minimo_nao_e_alarme(api, farinha):
    assert ver(api, farinha) == {
        "id": farinha, "name": "Farinha T", "unit": "g", "stock": "0.000",
        "min_stock": "0.000", "cost_per_unit": "0.000000", "low": False,
    }


def test_avisa_quando_chega_ao_minimo(api, leite):
    assert ver(api, leite)["low"] is True
    comprar(api, leite, quantity="5000")
    assert ver(api, leite)["low"] is True
    comprar(api, leite, quantity="0.001")
    assert ver(api, leite)["low"] is False


def test_stock_negativo_avisa_mesmo_sem_minimo(api, conn, farinha):
    conn.execute(
        "INSERT INTO stock_movement (ingredient_id, type, quantity) VALUES (%s, 'saida', -1)", (farinha,)
    )
    assert ver(api, farinha)["low"] is True


def test_editar_ingrediente(api, farinha):
    r = api.put(f"/ingredients/{farinha}", json={"name": " Farinha T55 ", "unit": "g", "min_stock": "2000"})
    assert r.status_code == 200, r.text
    assert (r.json()["name"], r.json()["min_stock"]) == ("Farinha T55", "2000.000")


def test_editar_com_nome_de_outro_da_409(api, farinha, leite):
    r = api.put(f"/ingredients/{farinha}", json={"name": "leite t", "unit": "g", "min_stock": "0"})
    assert r.status_code == 409


def test_medida_so_muda_antes_de_haver_historico(api, farinha):
    corpo = {"name": "Farinha T", "unit": "un", "min_stock": "0"}
    assert api.put(f"/ingredients/{farinha}", json=corpo).status_code == 200
    comprar(api, farinha, quantity="10")
    r = api.put(f"/ingredients/{farinha}", json=corpo | {"unit": "g"})
    assert r.status_code == 409
    assert ver(api, farinha)["unit"] == "un"


@pytest.mark.parametrize("campo", ["name", "unit", "min_stock"])
def test_editar_exige_todos_os_campos(api, farinha, campo):
    corpo = {"name": "F", "unit": "g", "min_stock": "0"}
    del corpo[campo]
    assert api.put(f"/ingredients/{farinha}", json=corpo).status_code == 422


def test_editar_inexistente_da_404(api):
    corpo = {"name": "F", "unit": "g", "min_stock": "0"}
    assert api.put("/ingredients/999999", json=corpo).status_code == 404


# ---------- compras ----------

def test_o_preco_por_litro_nao_perde_precisao(api, leite):
    """Com 4 casas decimais, 0,85 € por litro ficava guardado como 0,90 €."""
    r = comprar(api, leite, quantity="1000", total_paid="0.85")
    assert r.status_code == 201, r.text
    assert Decimal(r.json()["unit_cost"]) * 1000 == Decimal("0.85")
    assert Decimal(ver(api, leite)["cost_per_unit"]) * 1000 == Decimal("0.85")


def test_compra_junta_se_as_despesas(api, conn, farinha):
    r = comprar(api, farinha, quantity="2000", total_paid="1.80", add_expense=True)
    assert r.status_code == 201, r.text
    assert r.json()["stock"] == "2000.000"
    assert r.json()["expense_id"] is not None
    assert despesas(conn) == [("Farinha T, 2 kg", Decimal("1.80"), "compras", True)]


def test_compra_sem_juntar_as_despesas(api, conn, farinha):
    r = comprar(api, farinha, quantity="2000", total_paid="1.80")
    assert r.json()["expense_id"] is None
    assert despesas(conn) == []


@pytest.mark.parametrize("unidade,quantidade,texto", [
    ("g", "500", "500 g"), ("g", "1000", "1 kg"), ("ml", "1500", "1,5 L"), ("un", "24", "24 un."), ("g", "20000", "20 kg"),
])
def test_a_despesa_le_se_como_uma_pessoa_escreve(api, conn, unidade, quantidade, texto):
    i = api.post("/ingredients", json={"name": "Coisa", "unit": unidade}).json()["id"]
    comprar(api, i, quantity=quantidade, total_paid="1", add_expense=True)
    assert despesas(conn)[0][0] == f"Coisa, {texto}"


def test_compra_sem_preco_nao_mexe_no_custo(api, farinha):
    comprar(api, farinha, quantity="1000", total_paid="1.00")
    comprar(api, farinha, quantity="1000")
    assert ver(api, farinha)["cost_per_unit"] == "0.001000"


@pytest.mark.parametrize("corpo", [
    {"quantity": "1", "total_paid": "1", "unit_cost": "1"},
    {"quantity": "1", "add_expense": True},
    {"quantity": "0", "total_paid": "1"},
    {"quantity": "1", "total_paid": "-1"},
    {"quantity": "1", "total_paid": "1.234"},
    {"quantity": "0.001", "total_paid": "99999999"},
])
def test_compra_invalida_da_422_e_nada_fica(api, conn, farinha, corpo):
    assert comprar(api, farinha, **corpo).status_code == 422


# ---------- contagens ----------

def test_contar_corrige_e_deixa_rasto(api, conn, farinha):
    comprar(api, farinha, quantity="1000")
    r = api.post(f"/ingredients/{farinha}/count", json={"counted": "850"})
    assert r.json() == {"before": "1000.000", "counted": "850", "difference": "-150.000"}
    assert ver(api, farinha)["stock"] == "850.000"
    assert conn.execute(
        "SELECT quantity, note, created_by IS NOT NULL FROM stock_movement WHERE type = 'ajuste'"
    ).fetchall() == [(Decimal("-150.000"), "Contagem", True)]


def test_contar_o_mesmo_nao_cria_movimento(api, conn, farinha):
    comprar(api, farinha, quantity="1000")
    assert api.post(f"/ingredients/{farinha}/count", json={"counted": "1000"}).status_code == 200
    assert conn.execute("SELECT count(*) FROM stock_movement").fetchone()[0] == 1


def test_contar_produtos_prontos(api, bola):
    r = api.post(f"/menu-items/{bola}/count", json={"counted": 7})
    assert r.json() == {"before": 0, "counted": 7, "difference": 7}
    assert api.get(f"/menu-items/{bola}").json()["stock_quantity"] == 7


def test_contar_o_que_nao_se_conta(api, farinha):
    avulso = api.post("/menu-items", json={"name_pt": "Água", "price": "1"}).json()["id"]
    assert api.post(f"/menu-items/{avulso}/count", json={"counted": 1}).status_code == 409
    assert api.post("/menu-items/999999/count", json={"counted": 1}).status_code == 404
    assert api.post("/ingredients/999999/count", json={"counted": "1"}).status_code == 404
    assert api.post(f"/ingredients/{farinha}/count", json={"counted": "-1"}).status_code == 422


def test_o_balcao_ve_quantas_estao_prontas(api, bola):
    avulso = api.post("/menu-items", json={"name_pt": "Água", "price": "1"}).json()["id"]
    api.post(f"/menu-items/{bola}/count", json={"counted": 7})
    prontas = {i["id"]: i["ready"] for i in api.get("/availability").json()}
    assert prontas == {bola: 7, avulso: None}


# ---------- receita "dá para N" ----------

def receita(api, item, rende, *linhas):
    return api.put(
        f"/menu-items/{item}/recipe",
        json={"recipe_yield": rende, "lines": [{"ingredient_id": i, "quantity": q} for i, q in linhas]},
    )


def test_receita_para_doze_volta_como_foi_escrita(api, bola, farinha):
    """500 g / 12 não dá conta certa: com 3 casas voltava como 500,004 g."""
    r = receita(api, bola, 12, (farinha, "500"))
    assert r.status_code == 200, r.text
    assert r.json()["recipe_yield"] == 12
    assert r.json()["recipe"][0]["quantity"] == "500.000"
    assert r.json()["missing_recipe"] is False


def test_fornada_gasta_o_que_a_receita_diz(api, bola, farinha):
    comprar(api, farinha, quantity="1200")
    receita(api, bola, 12, (farinha, "500"))
    r = api.post(f"/menu-items/{bola}/production", json={"quantity": 24})
    assert r.status_code == 201, r.text
    assert r.json()["consumed"] == [{"ingredient_id": farinha, "quantity": "1000.000"}]
    assert ver(api, farinha)["stock"] == "200.000"


def test_o_custo_da_receita_e_por_unidade(api, conn, bola, leite):
    comprar(api, leite, quantity="1000", total_paid="0.85")
    receita(api, bola, 10, (leite, "1000"))
    custo = conn.execute("SELECT recipe_cost FROM menu_item_margin WHERE id = %s", (bola,)).fetchone()[0]
    assert custo == Decimal("0.0850")


@pytest.mark.parametrize("rende,quantidade", [(0, "1"), (1001, "1"), (1000, "0"), (12, "-1")])
def test_receita_invalida_da_422(api, bola, farinha, rende, quantidade):
    assert receita(api, bola, rende, (farinha, quantidade)).status_code == 422


# ---------- fornadas pelo balcão ----------

def test_funcionario_regista_a_fornada_mas_nao_ve_custos(anon_api, login_as, conn, make_user):
    admin, staff = login_as("admin"), login_as("staff")
    f = anon_api.post("/ingredients", json={"name": "Farinha B", "unit": "g"}, headers=admin).json()["id"]
    b = anon_api.post(
        "/menu-items", json={"name_pt": "Bola B", "price": "1", "stock_mode": "batch"}, headers=admin
    ).json()["id"]
    anon_api.put(
        f"/menu-items/{b}/recipe",
        json={"recipe_yield": 2, "lines": [{"ingredient_id": f, "quantity": "100"}]}, headers=admin,
    )
    lista = anon_api.get("/production", headers=staff)
    assert lista.status_code == 200, lista.text
    assert lista.json() == [{
        "id": b, "name_pt": "Bola B", "image_url": None, "stock_quantity": 0, "recipe_yield": 2,
        "recipe": [{"ingredient_id": f, "name": "Farinha B", "unit": "g", "per_unit": "50.000000", "stock": "0.000"}],
    }]
    assert anon_api.post(f"/menu-items/{b}/production", json={"quantity": 3}, headers=staff).status_code == 201
    quem = conn.execute(
        "SELECT u.role FROM item_stock_movement m JOIN app_user u ON u.id = m.created_by"
    ).fetchone()[0]
    assert quem == "staff"
    assert anon_api.get("/ingredients", headers=staff).status_code == 403


def test_funcionario_conta_os_prontos_e_fica_registado(anon_api, login_as, conn):
    admin, staff = login_as("admin"), login_as("staff")
    b = anon_api.post(
        "/menu-items", json={"name_pt": "Bola C", "price": "1", "stock_mode": "batch"}, headers=admin
    ).json()["id"]
    r = anon_api.post(f"/menu-items/{b}/count", json={"counted": 4}, headers=staff)
    assert r.json() == {"before": 0, "counted": 4, "difference": 4}
    assert conn.execute(
        "SELECT m.type::text, u.role FROM item_stock_movement m JOIN app_user u ON u.id = m.created_by"
    ).fetchall() == [("ajuste", "staff")]


def test_uma_fornada_poe_outra_vez_a_venda(api, bola, farinha):
    receita(api, bola, 1, (farinha, "50"))
    api.patch(f"/availability/{bola}", json={"available": False})
    api.post(f"/menu-items/{bola}/production", json={"quantity": 3})
    linha = next(i for i in api.get("/availability").json() if i["id"] == bola)
    assert (linha["available"], linha["ready"]) == (True, 3)


# ---------- histórico ----------

def test_historico_junta_ingredientes_e_produtos(api, conn, bola, farinha):
    conn.execute("INSERT INTO cafe_table (number) VALUES (91)")
    comprar(api, farinha, quantity="1000", total_paid="0.90")
    receita(api, bola, 1, (farinha, "50"))
    api.post(f"/menu-items/{bola}/production", json={"quantity": 2})
    pedido = api.post("/orders", json={"table_number": 91, "items": [{"menu_item_id": bola, "quantity": 1}]}).json()
    h = api.get("/stock/history").json()
    assert {(x["kind"], x["name"], x["type"], x["quantity"], x["order_number"]) for x in h} == {
        ("ingredient", "Farinha T", "entrada", "1000.000", None),
        ("item", "Bola T", "producao", "2", None),
        ("ingredient", "Farinha T", "producao", "-100.000", None),
        ("item", "Bola T", "venda", "-1", pedido["order_number"]),
    }
    assert all(x["created_by"] == "admin.fixture@cafe.test" for x in h)
    assert len(api.get("/stock/history", params={"limit": 2}).json()) == 2
    assert api.get("/stock/history", params={"limit": 501}).status_code == 422
