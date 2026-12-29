"""Painel: ordenar as categorias do menu."""
import pytest


@pytest.fixture
def ids(api, conn):
    conn.execute("DELETE FROM category")
    return [
        api.post("/categories", json={"name_pt": nome, "sort_order": 5}).json()["id"]
        for nome in ("Ana", "Bia", "Caio")
    ]


def nomes(api):
    return [c["name_pt"] for c in api.get("/categories").json()]


def ordenar(api, ids):
    return api.put("/categories/order", json={"ids": ids})


def test_a_ordem_enviada_passa_a_ser_a_do_menu(api, ids):
    a, b, c = ids
    assert ordenar(api, [c, a, b]).status_code == 204
    assert nomes(api) == ["Caio", "Ana", "Bia"]
    assert [x["sort_order"] for x in api.get("/categories").json()] == [1, 2, 3]


@pytest.mark.parametrize("estragar", [
    lambda i: i[:2],
    lambda i: [*i, 999999],
    lambda i: [i[0], i[0], i[1]],
    lambda i: [],
], ids=["falta uma", "uma a mais", "repetida", "vazia"])
def test_lista_que_nao_bate_certo_nao_muda_nada(api, ids, estragar):
    r = ordenar(api, estragar(ids))
    assert r.status_code == 409
    assert r.json()["detail"] == "As categorias mudaram. Veja a lista de novo."
    assert nomes(api) == ["Ana", "Bia", "Caio"]


def test_corpo_invalido_da_422(api, ids):
    assert api.put("/categories/order", json={"ids": ["x"]}).status_code == 422
    assert api.put("/categories/order", json={}).status_code == 422
