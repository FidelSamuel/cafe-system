"""Balcão: marcar itens como esgotados e voltar a pô-los à venda."""
import pytest


@pytest.fixture
def itens(conn):
    doces = conn.execute(
        "INSERT INTO category (name_pt, sort_order) VALUES ('Doces de teste', -20) RETURNING id"
    ).fetchone()[0]
    cafes = conn.execute(
        "INSERT INTO category (name_pt, sort_order) VALUES ('Cafés de teste', -10) RETURNING id"
    ).fetchone()[0]

    def criar(nome, categoria=None, modo="none", active=True):
        return conn.execute(
            "INSERT INTO menu_item (name_pt, price, category_id, stock_mode, active) "
            "VALUES (%s, 1.50, %s, %s, %s) RETURNING id",
            (nome, categoria, modo, active),
        ).fetchone()[0]

    return {
        "doces": doces,
        "solto": criar("Avulso de teste"),
        "galao": criar("Galão de teste", cafes),
        "queijada": criar("Queijada de teste", doces),
        "eclair": criar("Éclair de teste", doces),
        "sem_receita": criar("Tosta de teste", cafes, modo="on_demand"),
        "arquivado": criar("Arquivado de teste", doces, active=False),
    }


def mudar(api, item_id, available):
    return api.patch(f"/availability/{item_id}", json={"available": available})


def no_cardapio(api, item_id):
    return item_id in {i["id"] for i in api.get("/public/menu").json()}


def test_lista_traz_so_o_necessario(api, conn, itens):
    conn.execute(
        "UPDATE menu_item SET image_url = '/fotos/eclair.webp' WHERE id = %s", (itens["eclair"],)
    )
    linha = next(i for i in api.get("/availability").json() if i["id"] == itens["eclair"])
    assert linha == {
        "id": itens["eclair"],
        "name_pt": "Éclair de teste",
        "category_id": itens["doces"],
        "category_name_pt": "Doces de teste",
        "image_url": "/fotos/eclair.webp",
        "available": True,
        "missing_recipe": False,
        "ready": None,
    }


def test_lista_por_categoria_e_itens_sem_categoria_no_fim(api, itens):
    nomes = {v: k for k, v in itens.items() if k != "doces"}
    ordem = [nomes[i["id"]] for i in api.get("/availability").json() if i["id"] in nomes]
    assert set(ordem[:2]) == {"eclair", "queijada"}
    assert ordem[2:] == ["galao", "sem_receita", "solto"]


def test_lista_nao_mostra_itens_arquivados(api, itens):
    assert itens["arquivado"] not in {i["id"] for i in api.get("/availability").json()}


def test_lista_avisa_que_falta_a_receita(api, itens):
    linha = next(i for i in api.get("/availability").json() if i["id"] == itens["sem_receita"])
    assert linha["missing_recipe"] is True


def test_esgotar_tira_do_cardapio_mas_continua_na_lista(api, itens):
    r = mudar(api, itens["eclair"], False)
    assert r.status_code == 200, r.text
    assert r.json()["available"] is False
    assert not no_cardapio(api, itens["eclair"])
    linha = next(i for i in api.get("/availability").json() if i["id"] == itens["eclair"])
    assert linha["available"] is False


def test_voltar_a_ter_poe_de_novo_no_cardapio(api, itens):
    mudar(api, itens["eclair"], False)
    r = mudar(api, itens["eclair"], True)
    assert r.status_code == 200
    assert r.json()["available"] is True
    assert no_cardapio(api, itens["eclair"])


def test_repetir_o_mesmo_estado_nao_e_erro(api, itens):
    assert mudar(api, itens["eclair"], False).status_code == 200
    r = mudar(api, itens["eclair"], False)
    assert r.status_code == 200
    assert r.json()["available"] is False


def test_esgotar_so_mexe_nesse_item(api, itens):
    mudar(api, itens["eclair"], False)
    assert no_cardapio(api, itens["queijada"])


def test_item_esgotado_nao_pode_ser_pedido(api, conn, itens):
    conn.execute("INSERT INTO cafe_table (number) VALUES (73)")
    mudar(api, itens["eclair"], False)
    r = api.post(
        "/orders",
        json={"table_number": 73, "items": [{"menu_item_id": itens["eclair"], "quantity": 1}]},
    )
    assert r.status_code == 409


def test_item_inexistente_ou_arquivado_da_404(api, itens):
    for item_id in (999999, itens["arquivado"]):
        r = mudar(api, item_id, False)
        assert r.status_code == 404
        assert r.json()["detail"] == "Item não encontrado"


@pytest.mark.parametrize("corpo", [{}, {"available": None}, {"available": "nao"}, {"available": 0}])
def test_corpo_invalido_da_422(api, itens, corpo):
    assert api.patch(f"/availability/{itens['eclair']}", json=corpo).status_code == 422


def test_funcionario_do_balcao_pode_esgotar(anon_api, login_as, itens):
    headers = login_as("staff")
    assert anon_api.get("/availability", headers=headers).status_code == 200
    r = anon_api.patch(
        f"/availability/{itens['eclair']}", json={"available": False}, headers=headers
    )
    assert r.status_code == 200
