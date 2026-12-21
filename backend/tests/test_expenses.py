"""Despesas: só o administrador regista, lista, edita e apaga."""
from decimal import Decimal


def nova(api, **campos):
    corpo = {"description": "Leite", "amount": "12.30", "category": "compras", "expense_date": "2026-03-10"}
    corpo.update(campos)
    return api.post("/expenses", json=corpo)


def hoje_em_lisboa(conn):
    return conn.execute("SELECT ((now() AT TIME ZONE 'Europe/Lisbon')::date)::text").fetchone()[0]


# ---------------- criar ----------------

def test_admin_regista_uma_despesa_e_fica_o_autor(anon_api, login_as):
    admin = login_as("admin")
    eu = anon_api.get("/auth/me", headers=admin).json()["id"]
    r = anon_api.post(
        "/expenses",
        json={"description": "  Renda de março  ", "amount": "850.00", "category": "renda", "expense_date": "2026-03-01"},
        headers=admin,
    )
    assert r.status_code == 201, r.text
    corpo = r.json()
    assert corpo["description"] == "Renda de março"  # espaços nas pontas cortados
    assert Decimal(corpo["amount"]) == Decimal("850.00")
    assert corpo["category"] == "renda"
    assert corpo["expense_date"] == "2026-03-01"
    assert corpo["created_by"] == eu


def test_sem_data_usa_hoje_em_lisboa_e_sem_categoria_usa_outro(api, conn):
    r = api.post("/expenses", json={"description": "Gás", "amount": "40"})
    assert r.status_code == 201
    assert r.json()["expense_date"] == hoje_em_lisboa(conn)
    assert r.json()["category"] == "outro"


def test_dados_invalidos_dao_422(api):
    assert nova(api, amount="-1").status_code == 422
    assert nova(api, amount="1.234").status_code == 422  # no máximo 2 casas
    assert nova(api, amount="123456789.00").status_code == 422  # passa de 10 dígitos
    assert nova(api, category="luxo").status_code == 422
    assert nova(api, description="   ").status_code == 422
    assert nova(api, description="x" * 201).status_code == 422
    assert nova(api, note="x" * 501).status_code == 422
    assert nova(api, expense_date="2026-02-30").status_code == 422


def test_valor_zero_e_aceite(api):
    assert nova(api, amount="0").status_code == 201


# ---------------- listar ----------------

def test_lista_da_mais_recente_para_a_mais_antiga(api):
    a = nova(api, description="A", expense_date="2026-03-01").json()["id"]
    b = nova(api, description="B", expense_date="2026-03-05").json()["id"]
    c = nova(api, description="C", expense_date="2026-03-05").json()["id"]
    ids = [e["id"] for e in api.get("/expenses").json()]
    assert ids == [c, b, a]  # mesma data: a mais nova primeiro


def test_filtra_por_periodo_fechado_e_por_categoria(api):
    nova(api, description="Antes", expense_date="2026-02-28")
    nova(api, description="Inicio", expense_date="2026-03-01", category="renda")
    nova(api, description="Fim", expense_date="2026-03-31")
    nova(api, description="Depois", expense_date="2026-04-01")
    periodo = api.get("/expenses", params={"start": "2026-03-01", "end": "2026-03-31"}).json()
    assert sorted(e["description"] for e in periodo) == ["Fim", "Inicio"]
    renda = api.get("/expenses", params={"category": "renda"}).json()
    assert [e["description"] for e in renda] == ["Inicio"]


def test_periodo_ao_contrario_da_422(api):
    r = api.get("/expenses", params={"start": "2026-04-01", "end": "2026-03-01"})
    assert r.status_code == 422
    assert r.json()["detail"] == "O início do período é depois do fim"


# ---------------- ver, editar e apagar ----------------

def test_ver_uma_despesa(api):
    criada = nova(api).json()
    r = api.get(f"/expenses/{criada['id']}")
    assert r.status_code == 200
    assert r.json() == criada


def test_editar_substitui_os_campos_e_mantem_o_autor(api):
    criada = nova(api, note="nota velha").json()
    r = api.put(
        f"/expenses/{criada['id']}",
        json={"description": "Leite (corrigido)", "amount": "13.10", "category": "compras", "expense_date": "2026-03-11"},
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["description"] == "Leite (corrigido)"
    assert Decimal(corpo["amount"]) == Decimal("13.10")
    assert corpo["expense_date"] == "2026-03-11"
    assert corpo["note"] is None  # PUT substitui: nota não enviada fica vazia
    assert corpo["created_by"] == criada["created_by"]


def test_editar_sem_data_mantem_a_data_original(api):
    criada = nova(api, expense_date="2026-01-15").json()
    r = api.put(f"/expenses/{criada['id']}", json={"description": "Leite", "amount": "1"})
    assert r.json()["expense_date"] == "2026-01-15"


def test_apagar_tira_da_lista(api):
    fica = nova(api, description="Fica").json()["id"]
    sai = nova(api, description="Sai").json()["id"]
    r = api.delete(f"/expenses/{sai}")
    assert r.status_code == 204
    assert r.content == b""
    assert [e["id"] for e in api.get("/expenses").json()] == [fica]


def test_despesa_inexistente_da_404_em_ver_editar_e_apagar(api):
    corpo = {"description": "X", "amount": "1"}
    for r in (api.get("/expenses/999999"), api.put("/expenses/999999", json=corpo), api.delete("/expenses/999999")):
        assert r.status_code == 404
        assert r.json()["detail"] == "Despesa não encontrada"


# ---------------- acesso ----------------

def test_balcao_nao_mexe_em_despesas_e_nada_e_gravado(anon_api, login_as, conn):
    staff = login_as("staff")
    corpo = {"description": "Tentativa", "amount": "5"}
    assert anon_api.post("/expenses", json=corpo, headers=staff).status_code == 403
    assert anon_api.get("/expenses", headers=staff).status_code == 403
    assert conn.execute("SELECT count(*) FROM expense").fetchone()[0] == 0
