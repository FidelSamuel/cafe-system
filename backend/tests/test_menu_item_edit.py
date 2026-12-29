"""Painel: editar um item, mudar só o preço, retirá-lo do menu e repô-lo."""
import pytest

MESA = 81


@pytest.fixture
def item(api):
    r = api.post(
        "/menu-items",
        json={"name_pt": "Bola de teste", "price": "1.60", "allergens": ["milk", "eggs"]},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def corpo(**mudancas):
    base = {
        "name_pt": "Bola de Berlim",
        "name_en": "Berliner",
        "name_es": "Berlinesa",
        "description_pt": "Recheada com creme.",
        "description_en": "Filled with custard.",
        "description_es": "Rellena de crema.",
        "category_id": None,
        "price": "1.80",
        "stock_mode": "none",
        "image_url": None,
        "allergens": ["gluten"],
        "allergen_free": False,
    }
    return base | mudancas


def editar(api, item_id, **mudancas):
    return api.put(f"/menu-items/{item_id}", json=corpo(**mudancas))


def no_menu(api, item_id):
    return next((i for i in api.get("/public/menu").json() if i["id"] == item_id), None)


def test_criar_ja_com_alergenos(api, item):
    assert api.get(f"/menu-items/{item}").json()["allergens"] == ["eggs", "milk"]


def test_editar_substitui_tudo(api, conn, item):
    categoria = conn.execute(
        "INSERT INTO category (name_pt) VALUES ('Categoria de teste') RETURNING id"
    ).fetchone()[0]
    r = editar(api, item, category_id=categoria)
    assert r.status_code == 200, r.text
    recebido = r.json()
    assert {k: recebido[k] for k in corpo()} == corpo(category_id=categoria)
    assert api.get(f"/menu-items/{item}").json() == recebido
    publico = no_menu(api, item)
    assert publico["name_en"] == "Berliner"
    assert [a["code"] for a in publico["allergens"]] == ["gluten"]


def test_campo_em_branco_conta_como_por_traduzir(api, item):
    r = editar(api, item, name_pt="  Bola  ", name_en="   ", description_es="")
    assert r.status_code == 200
    assert r.json()["name_pt"] == "Bola"
    assert r.json()["name_en"] is None
    assert r.json()["description_es"] is None


@pytest.mark.parametrize("campo", ["allergens", "allergen_free", "image_url", "category_id", "stock_mode"])
def test_esquecer_um_campo_importante_e_recusado(api, item, campo):
    """Sem isto, um pedido incompleto apagava os alérgenos sem ninguém dar por nada."""
    dados = corpo()
    del dados[campo]
    assert api.put(f"/menu-items/{item}", json=dados).status_code == 422
    assert api.get(f"/menu-items/{item}").json()["allergens"] == ["eggs", "milk"]


@pytest.mark.parametrize(
    "mudanca",
    [
        {"name_pt": "   "},
        {"name_pt": "x" * 121},
        {"description_en": "x" * 1001},
        {"price": "-1"},
        {"price": "1.234"},
        {"stock_mode": "outro"},
        {"allergens": ["inventado"]},
        {"allergens": ["milk", "milk"]},
        {"image_url": "javascript:alert(1)"},
        {"image_url": "/photos/../segredo.webp"},
        {"image_url": "/photos/" + "a" * 64 + ".webp"},
    ],
)
def test_dados_invalidos_dao_422(api, item, mudanca):
    assert editar(api, item, **mudanca).status_code == 422


def test_categoria_inexistente_da_422(api, item):
    r = editar(api, item, category_id=999999)
    assert r.status_code == 422
    assert r.json()["detail"] == "Categoria inexistente"


def test_deixar_de_ser_em_lote_ajusta_as_unidades_com_historico(api, conn, item):
    assert editar(api, item, stock_mode="batch").status_code == 200
    conn.execute(
        "INSERT INTO item_stock_movement (menu_item_id, type, quantity) VALUES (%s, 'producao', 12)",
        (item,),
    )
    r = editar(api, item, stock_mode="none")
    assert r.status_code == 200, r.text
    assert r.json()["stock_quantity"] == 0
    ajuste = conn.execute(
        "SELECT quantity, created_by IS NOT NULL FROM item_stock_movement "
        "WHERE menu_item_id = %s AND type = 'ajuste'",
        (item,),
    ).fetchall()
    assert ajuste == [(-12, True)]


def test_continuar_em_lote_nao_mexe_nas_unidades(api, conn, item):
    editar(api, item, stock_mode="batch")
    conn.execute(
        "INSERT INTO item_stock_movement (menu_item_id, type, quantity) VALUES (%s, 'producao', 12)",
        (item,),
    )
    assert editar(api, item, stock_mode="batch", price="2.00").json()["stock_quantity"] == 12


def test_mudar_so_o_preco(api, item):
    antes = api.get(f"/menu-items/{item}").json()
    r = api.patch(f"/menu-items/{item}/price", json={"price": "1.75"})
    assert r.status_code == 200, r.text
    assert r.json() == antes | {"price": "1.75"}


@pytest.mark.parametrize("preco", [None, "-0.01", "1.234", "abc"])
def test_preco_invalido_da_422(api, item, preco):
    assert api.patch(f"/menu-items/{item}/price", json={"price": preco}).status_code == 422


def test_mudar_o_preco_nao_altera_pedidos_ja_feitos(api, conn, item):
    conn.execute("INSERT INTO cafe_table (number) VALUES (%s)", (MESA,))
    pedido = api.post(
        "/orders", json={"table_number": MESA, "items": [{"menu_item_id": item, "quantity": 2}]}
    ).json()
    api.patch(f"/menu-items/{item}/price", json={"price": "9.99"})
    assert api.get(f"/orders/{pedido['id']}").json()["total"] == "3.20"


def test_retirar_esconde_e_repor_devolve_tal_como_estava(api, item):
    antes = api.get(f"/menu-items/{item}").json()
    assert api.post(f"/menu-items/{item}/archive").status_code == 204
    assert no_menu(api, item) is None
    assert item not in {i["id"] for i in api.get("/menu-items").json()}
    assert item in {i["id"] for i in api.get("/menu-items", params={"archived": True}).json()}
    assert editar(api, item).status_code == 404
    assert api.patch(f"/menu-items/{item}/price", json={"price": "2"}).status_code == 404

    assert api.post(f"/menu-items/{item}/restore").status_code == 204
    assert api.get(f"/menu-items/{item}").json() == antes
    assert item not in {i["id"] for i in api.get("/menu-items", params={"archived": True}).json()}
    assert no_menu(api, item) is not None


def test_repetir_retirar_ou_repor_nao_e_erro(api, item):
    for acao in ("archive", "archive", "restore", "restore"):
        assert api.post(f"/menu-items/{item}/{acao}").status_code == 204


def test_item_inexistente_da_404(api):
    assert editar(api, 999999).status_code == 404
    assert api.patch("/menu-items/999999/price", json={"price": "1"}).status_code == 404
    assert api.post("/menu-items/999999/archive").status_code == 404
    assert api.post("/menu-items/999999/restore").status_code == 404
