"""As vendas são só do admin: nenhuma rota do balcão pode deixar somá-las."""
import pytest

from tests.test_access_matrix import ACESSO

TOTAL = "777.77"  # um valor que não aparece por acaso


@pytest.fixture
def cafe(anon_api, login_as, conn):
    """Um pedido pago, um cancelado e um aberto, com um ingrediente e uma despesa."""
    admin = login_as("admin")
    conn.execute("INSERT INTO cafe_table (number) VALUES (71), (72)")
    caro = anon_api.post("/menu-items", json={"name_pt": "Caro", "price": TOTAL}, headers=admin).json()["id"]
    barato = anon_api.post("/menu-items", json={"name_pt": "Barato", "price": "1"}, headers=admin).json()["id"]

    def pedir(item, mesa):
        corpo = {"table_number": mesa, "items": [{"menu_item_id": item, "quantity": 1}]}
        return anon_api.post("/orders", json=corpo, headers=admin).json()["id"]

    ids = {"pago": pedir(caro, 71), "cancelado": pedir(caro, 71), "aberto": pedir(barato, 72)}
    anon_api.post(f"/orders/{ids['pago']}/pay", json={"payment_method": "cash"}, headers=admin)
    anon_api.post(f"/orders/{ids['cancelado']}/cancel", headers=admin)
    anon_api.post("/expenses", json={"description": "Renda", "amount": TOTAL}, headers=admin)
    # O preço está no menu, que é público: só interessa se aparece o que se vendeu.
    conn.execute("UPDATE menu_item SET price = 2 WHERE id = %s", (caro,))
    return ids, admin, login_as("staff")


def test_nenhuma_rota_do_balcao_mostra_vendas_ou_despesas(anon_api, cafe):
    ids, _, staff = cafe
    rotas = [c for (m, c), quem in ACESSO.items() if m == "GET" and quem in ("staff", "auth")]
    assert "/orders" in rotas
    for rota in rotas:
        for pedido in ids.values():
            r = anon_api.get(rota.replace("{order_id}", str(pedido)), headers=staff)
            assert TOTAL not in r.text, rota


@pytest.mark.parametrize("filtro", ["", "?status=paid", "?status=cancelled", "?table_number=71"])
def test_o_balcao_so_ve_pedidos_abertos(anon_api, cafe, filtro):
    ids, admin, staff = cafe
    vistos = {p["id"] for p in anon_api.get(f"/orders{filtro}", headers=staff).json()}
    assert vistos <= {ids["aberto"]}
    if filtro == "":
        assert vistos == {ids["aberto"]}
        todos = {p["id"] for p in anon_api.get("/orders", headers=admin).json()}
        assert todos == set(ids.values())


def test_o_balcao_nao_abre_um_pedido_fechado(anon_api, cafe):
    ids, admin, staff = cafe
    assert anon_api.get(f"/orders/{ids['aberto']}", headers=staff).status_code == 200
    for fechado in ("pago", "cancelado"):
        assert anon_api.get(f"/orders/{ids[fechado]}", headers=staff).status_code == 404
        assert anon_api.get(f"/orders/{ids[fechado]}", headers=admin).status_code == 200
