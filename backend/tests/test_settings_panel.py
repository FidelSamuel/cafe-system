"""Definições: a equipa e as mesas."""
import pytest

SENHA = "uma-senha-bem-longa"


@pytest.fixture
def equipa(anon_api, login_as):
    """A API com uma administradora de sessão aberta, e uma empregada criada por ela."""
    admin = login_as("admin")
    marta = anon_api.post(
        "/users",
        json={"name": " Marta ", "email": "marta@cafe.test", "password": SENHA, "role": "staff"},
        headers=admin,
    ).json()
    return anon_api, admin, marta


def entrar(api):
    return api.post("/auth/login", json={"email": "marta@cafe.test", "password": SENHA})


def sessao(api):
    return {"Authorization": f"Bearer {entrar(api).json()['token']}"}


# ---------- equipa ----------

def test_a_conta_guarda_o_nome_sem_espacos(equipa):
    api, admin, marta = equipa
    assert marta["name"] == "Marta"
    assert marta in api.get("/users", headers=admin).json()


def test_conta_antiga_sem_nome_continua_a_aparecer(equipa):
    api, admin, _ = equipa
    nomes = {u["email"]: u["name"] for u in api.get("/users", headers=admin).json()}
    assert None in nomes.values()


@pytest.mark.parametrize("nome", ["", "   ", "x" * 81])
def test_nome_invalido_da_422(equipa, nome):
    api, admin, marta = equipa
    r = api.put(f"/users/{marta['id']}", json={"name": nome, "role": "staff"}, headers=admin)
    assert r.status_code == 422


def test_mudar_a_funcao_vale_logo_na_sessao_aberta(equipa):
    api, admin, marta = equipa
    dela = sessao(api)
    assert api.get("/expenses", headers=dela).status_code == 403
    r = api.put(f"/users/{marta['id']}", json={"name": "Marta S.", "role": "admin"}, headers=admin)
    assert (r.json()["name"], r.json()["role"]) == ("Marta S.", "admin")
    assert api.get("/expenses", headers=dela).status_code == 200
    api.put(f"/users/{marta['id']}", json={"name": "Marta S.", "role": "staff"}, headers=admin)
    assert api.get("/expenses", headers=dela).status_code == 403


def test_ninguem_tira_a_propria_funcao(equipa):
    api, admin, _ = equipa
    eu = api.get("/auth/me", headers=admin).json()["id"]
    assert api.put(f"/users/{eu}", json={"name": "Eu", "role": "staff"}, headers=admin).status_code == 409
    assert api.put(f"/users/{eu}", json={"name": "Eu", "role": "admin"}, headers=admin).status_code == 200


def test_desligar_e_voltar_a_ligar(equipa):
    api, admin, marta = equipa
    dela = sessao(api)
    api.post(f"/users/{marta['id']}/deactivate", headers=admin)
    assert api.get("/orders", headers=dela).status_code == 401
    assert entrar(api).status_code == 401
    r = api.post(f"/users/{marta['id']}/activate", headers=admin)
    assert r.json()["active"] is True
    assert api.get("/orders", headers=dela).status_code == 401  # a sessão antiga não volta
    assert entrar(api).status_code == 200


def test_conta_inexistente_da_404(equipa):
    api, admin, _ = equipa
    assert api.put("/users/999999", json={"name": "X", "role": "staff"}, headers=admin).status_code == 404
    assert api.post("/users/999999/activate", headers=admin).status_code == 404


def test_o_historico_do_stock_mostra_o_nome(equipa):
    api, admin, marta = equipa
    api.put(f"/users/{marta['id']}", json={"name": "Marta", "role": "admin"}, headers=admin)
    dela = sessao(api)
    i = api.post("/ingredients", json={"name": "Farinha D", "unit": "g"}, headers=dela).json()["id"]
    api.post(f"/ingredients/{i}/entries", json={"quantity": "10"}, headers=dela)
    assert api.get("/stock/history", headers=admin).json()[0]["created_by"] == "Marta"


# ---------- mesas ----------

def test_lista_diz_que_mesas_tem_tablet_sem_mostrar_o_codigo(api):
    for n in (1, 2):
        api.post("/tables", json={"number": n})
    codigo = api.post("/tables/2/device-token").json()["token"]
    r = api.get("/tables/devices")
    assert r.json() == [
        {"number": 1, "active": True, "has_tablet": False},
        {"number": 2, "active": True, "has_tablet": True},
    ]
    assert codigo not in r.text


def test_retirar_a_mesa_desliga_o_tablet_e_repor_nao_o_liga(api):
    api.post("/tables", json={"number": 3})
    tablet = {"X-Device-Token": api.post("/tables/3/device-token").json()["token"]}
    assert api.get("/device/bill", headers=tablet).status_code == 200
    assert api.put("/tables/3/active", json={"active": False}).json() == {"number": 3, "active": False}
    assert api.get("/device/bill", headers=tablet).status_code == 401
    api.put("/tables/3/active", json={"active": True})
    assert api.get("/device/bill", headers=tablet).status_code == 401
    assert api.get("/tables/devices").json() == [{"number": 3, "active": True, "has_tablet": False}]


def test_mesa_com_conta_aberta_nao_se_retira(api):
    api.post("/tables", json={"number": 4})
    item = api.post("/menu-items", json={"name_pt": "Café", "price": "1"}).json()["id"]
    pedido = api.post("/orders", json={"table_number": 4, "items": [{"menu_item_id": item, "quantity": 1}]}).json()["id"]
    r = api.put("/tables/4/active", json={"active": False})
    assert (r.status_code, r.json()["detail"]) == (409, "Esta mesa ainda tem uma conta por pagar")
    api.post(f"/orders/{pedido}/pay", json={"payment_method": "cash"})
    assert api.put("/tables/4/active", json={"active": False}).status_code == 200


def test_mesa_inexistente_ou_corpo_errado(api):
    assert api.put("/tables/99/active", json={"active": True}).status_code == 404
    api.post("/tables", json={"number": 5})
    assert api.put("/tables/5/active", json={"active": "sim"}).status_code == 422
