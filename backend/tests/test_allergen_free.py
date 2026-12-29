"""Alérgenos: "não tem nenhum" tem de ser confirmado, nunca assumido."""
import pytest


@pytest.fixture
def item(api):
    return api.post("/menu-items", json={"name_pt": "Água de teste", "price": "1.00"}).json()["id"]


def ver(api, item_id):
    painel = api.get(f"/menu-items/{item_id}").json()
    lista = next(i for i in api.get("/menu-items").json() if i["id"] == item_id)
    assert (painel["allergen_free"], painel["missing_allergens"]) == (
        lista["allergen_free"], lista["missing_allergens"],
    )
    publico = next(i for i in api.get("/public/menu").json() if i["id"] == item_id)
    assert publico["allergen_free"] == painel["allergen_free"]
    return painel["allergens"], painel["allergen_free"], painel["missing_allergens"]


def editar(api, item_id, allergens, allergen_free):
    return api.put(
        f"/menu-items/{item_id}",
        json={
            "name_pt": "Água de teste", "price": "1.00", "category_id": None,
            "stock_mode": "none", "image_url": None,
            "allergens": allergens, "allergen_free": allergen_free,
        },
    )


def test_item_novo_fica_por_confirmar(api, item):
    assert ver(api, item) == ([], False, True)


def test_confirmar_que_nao_tem_nenhum(api, item):
    assert editar(api, item, [], True).status_code == 200
    assert ver(api, item) == ([], True, False)


def test_criar_ja_confirmado(api):
    r = api.post("/menu-items", json={"name_pt": "Chá", "price": "1", "allergen_free": True})
    assert ver(api, r.json()["id"]) == ([], True, False)


def test_com_alergenos_nao_falta_nada(api, item):
    assert editar(api, item, ["milk"], False).status_code == 200
    assert ver(api, item) == (["milk"], False, False)


def test_ter_alergenos_e_estar_livre_deles_e_recusado(api, item):
    assert editar(api, item, ["milk"], True).status_code == 422
    assert ver(api, item) == ([], False, True)


def test_tirar_a_confirmacao(api, item):
    editar(api, item, [], True)
    editar(api, item, [], False)
    assert ver(api, item) == ([], False, True)


def test_a_rota_antiga_nunca_deixa_uma_confirmacao_errada(api, item):
    editar(api, item, [], True)
    api.put(f"/menu-items/{item}/allergens", json={"codes": ["milk"]})
    assert ver(api, item) == (["milk"], False, False)
    api.put(f"/menu-items/{item}/allergens", json={"codes": []})
    assert ver(api, item) == ([], False, True)


def test_mudar_o_preco_mantem_a_confirmacao(api, item):
    editar(api, item, [], True)
    api.patch(f"/menu-items/{item}/price", json={"price": "1.10"})
    assert ver(api, item) == ([], True, False)
