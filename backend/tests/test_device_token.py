"""Contrato do tablet da mesa: o token identifica a mesa; o corpo nunca decide a mesa."""
import hashlib
from decimal import Decimal


def preparar_cardapio(conn):
    """Um item que se vende sempre (stock_mode none) e um 'galão' sem receita."""
    simples = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES ('Agua', 1.00, 'none') RETURNING id"
    ).fetchone()[0]
    sem_receita = conn.execute(
        "INSERT INTO menu_item (name_pt, price, stock_mode) VALUES ('Galao', 2.00, 'on_demand') RETURNING id"
    ).fetchone()[0]
    return simples, sem_receita


def pedir(anon_api, headers, itens, **extra):
    return anon_api.post("/device/orders", json={"items": itens, **extra}, headers=headers)


# ---------------------------------------------------------------- admin gera / revoga
def test_admin_gera_token_que_aparece_uma_vez_e_fica_so_o_hash(anon_api, login_as, conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (7)")
    r = anon_api.post("/tables/7/device-token", headers=login_as("admin"))
    assert r.status_code == 201
    corpo = r.json()
    assert set(corpo) == {"number", "token"}
    assert corpo["number"] == 7
    assert len(corpo["token"]) >= 40

    guardado = conn.execute("SELECT device_token_hash FROM cafe_table WHERE number = 7").fetchone()[0]
    assert guardado != corpo["token"]
    assert guardado == hashlib.sha256(corpo["token"].encode()).hexdigest()

    # a listagem de mesas nunca mostra o token nem o hash
    mesas = anon_api.get("/tables", headers=login_as("admin")).json()
    assert all(set(m) == {"number", "active"} for m in mesas)


def test_token_gerado_funciona_no_tablet(anon_api, login_as, conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (7)")
    token = anon_api.post("/tables/7/device-token", headers=login_as("admin")).json()["token"]
    simples, _ = preparar_cardapio(conn)
    r = pedir(anon_api, {"X-Device-Token": token}, [{"menu_item_id": simples, "quantity": 1}])
    assert r.status_code == 201
    assert r.json()["table_number"] == 7


def test_gerar_outra_vez_invalida_o_token_antigo(anon_api, login_as, conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (7)")
    admin = login_as("admin")
    antigo = anon_api.post("/tables/7/device-token", headers=admin).json()["token"]
    novo = anon_api.post("/tables/7/device-token", headers=admin).json()["token"]
    assert antigo != novo
    simples, _ = preparar_cardapio(conn)
    itens = [{"menu_item_id": simples, "quantity": 1}]
    r = pedir(anon_api, {"X-Device-Token": antigo}, itens)
    assert r.status_code == 401
    assert r.json()["detail"] == "Token de mesa inválido"
    assert pedir(anon_api, {"X-Device-Token": novo}, itens).status_code == 201


def test_tokens_de_mesas_diferentes_sao_diferentes(anon_api, login_as, conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (1), (2)")
    admin = login_as("admin")
    t1 = anon_api.post("/tables/1/device-token", headers=admin).json()["token"]
    t2 = anon_api.post("/tables/2/device-token", headers=admin).json()["token"]
    assert t1 != t2


def test_gerar_token_de_mesa_inexistente_ou_inativa_da_404(anon_api, login_as, conn):
    conn.execute("INSERT INTO cafe_table (number, active) VALUES (8, FALSE)")
    admin = login_as("admin")
    for numero in (999, 8):
        r = anon_api.post(f"/tables/{numero}/device-token", headers=admin)
        assert r.status_code == 404
        assert r.json()["detail"] == "Mesa não encontrada"


def test_staff_nao_gera_nem_revoga_token(anon_api, login_as, conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (7)")
    staff = login_as("staff")
    for r in (
        anon_api.post("/tables/7/device-token", headers=staff),
        anon_api.delete("/tables/7/device-token", headers=staff),
    ):
        assert r.status_code == 403
        assert r.json()["detail"] == "Sem permissão para esta ação"
    assert conn.execute(
        "SELECT device_token_hash FROM cafe_table WHERE number = 7"
    ).fetchone()[0] is None


def test_revogar_para_o_tablet_e_so_dessa_mesa(anon_api, login_as, make_device, conn):
    numero, headers = make_device()
    _, outros = make_device()
    simples, _ = preparar_cardapio(conn)
    itens = [{"menu_item_id": simples, "quantity": 1}]

    r = anon_api.delete(f"/tables/{numero}/device-token", headers=login_as("admin"))
    assert r.status_code == 204
    assert pedir(anon_api, headers, itens).status_code == 401
    assert pedir(anon_api, outros, itens).status_code == 201


def test_revogar_mesa_inexistente_da_404(anon_api, login_as):
    r = anon_api.delete("/tables/999/device-token", headers=login_as("admin"))
    assert r.status_code == 404
    assert r.json()["detail"] == "Mesa não encontrada"


def test_mesa_desativada_perde_o_acesso_do_tablet(anon_api, make_device, conn):
    numero, headers = make_device()
    conn.execute("UPDATE cafe_table SET active = FALSE WHERE number = %s", (numero,))
    simples, _ = preparar_cardapio(conn)
    r = pedir(anon_api, headers, [{"menu_item_id": simples, "quantity": 1}])
    assert r.status_code == 401
    assert r.json()["detail"] == "Token de mesa inválido"


# ---------------------------------------------------------------- pedido do tablet
def test_pedido_do_tablet_usa_a_mesa_do_token_e_ignora_o_corpo(anon_api, make_device, conn):
    numero, headers = make_device()
    outra, _ = make_device()
    simples, _ = preparar_cardapio(conn)
    r = pedir(
        anon_api, headers, [{"menu_item_id": simples, "quantity": 2}],
        table_number=outra, notes="sem gelo",
    )
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["table_number"] == numero
    assert corpo["status"] == "pending"
    assert corpo["notes"] == "sem gelo"
    assert Decimal(corpo["total"]) == Decimal("2.00")
    noutra = conn.execute(
        "SELECT count(*) FROM customer_order WHERE table_number = %s", (outra,)
    ).fetchone()[0]
    assert noutra == 0


def test_pedido_do_tablet_valida_o_corpo(anon_api, make_device, conn):
    _, headers = make_device()
    simples, _ = preparar_cardapio(conn)
    assert pedir(anon_api, headers, []).status_code == 422
    assert pedir(anon_api, headers, [{"menu_item_id": simples, "quantity": 0}]).status_code == 422
    assert pedir(anon_api, headers, [{"menu_item_id": simples, "quantity": 21}]).status_code == 422
    assert pedir(anon_api, headers, [{"menu_item_id": simples, "quantity": 1}], notes="x" * 201).status_code == 422
    trinta_e_um = [{"menu_item_id": simples + i, "quantity": 1} for i in range(31)]
    assert pedir(anon_api, headers, trinta_e_um).status_code == 422


def test_item_inexistente_da_404(anon_api, make_device):
    _, headers = make_device()
    r = pedir(anon_api, headers, [{"menu_item_id": 999999, "quantity": 1}])
    assert r.status_code == 404
    assert r.json()["detail"] == "Item não encontrado"


def test_item_sem_receita_da_409_generico_sem_detalhes_internos(anon_api, make_device, conn):
    _, headers = make_device()
    _, galao = preparar_cardapio(conn)
    r = pedir(anon_api, headers, [{"menu_item_id": galao, "quantity": 1}])
    assert r.status_code == 409
    assert r.json()["detail"] == "Item indisponível no momento"
    assert "receita" not in r.text.lower()
    assert conn.execute("SELECT count(*) FROM customer_order").fetchone()[0] == 0


def test_tablet_lista_so_os_pedidos_abertos_da_propria_mesa(anon_api, make_device, conn):
    n1, h1 = make_device()
    n2, h2 = make_device()
    simples, _ = preparar_cardapio(conn)
    itens = [{"menu_item_id": simples, "quantity": 1}]
    p1a = pedir(anon_api, h1, itens).json()["id"]
    p1b = pedir(anon_api, h1, itens).json()["id"]
    p1c = pedir(anon_api, h1, itens).json()["id"]
    p2 = pedir(anon_api, h2, itens).json()["id"]
    conn.execute("UPDATE customer_order SET status = 'cancelled' WHERE id = %s", (p1c,))

    r1 = anon_api.get("/device/orders", headers=h1)
    assert r1.status_code == 200
    assert [p["id"] for p in r1.json()] == [p1b, p1a]  # mais recente primeiro; sem o cancelado
    assert all(p["table_number"] == n1 for p in r1.json())

    r2 = anon_api.get("/device/orders", headers=h2)
    assert [p["id"] for p in r2.json()] == [p2]
    assert all(p["table_number"] == n2 for p in r2.json())


def test_mesa_sem_pedidos_recebe_lista_vazia(anon_api, make_device):
    _, headers = make_device()
    r = anon_api.get("/device/orders", headers=headers)
    assert r.status_code == 200
    assert r.json() == []


def test_nao_existe_rota_para_pedir_um_pedido_pelo_numero(anon_api, make_device, conn):
    """O tablet não tem como nem perguntar por um pedido (a consulta é só pela mesa do token)."""
    _, h1 = make_device()
    _, h2 = make_device()
    simples, _ = preparar_cardapio(conn)
    pedido = pedir(anon_api, h1, [{"menu_item_id": simples, "quantity": 1}]).json()["id"]
    for headers in (h1, h2):
        r = anon_api.get(f"/device/orders/{pedido}", headers=headers)
        assert r.status_code in (404, 405)
        assert "table_number" not in r.text


def test_tablet_nao_consegue_pagar_nem_cancelar_nem_avancar(anon_api, make_device, conn):
    _, headers = make_device()
    simples, _ = preparar_cardapio(conn)
    pedido = pedir(anon_api, headers, [{"menu_item_id": simples, "quantity": 1}]).json()["id"]
    for r in (
        anon_api.post(f"/orders/{pedido}/pay", json={"payment_method": "cash"}, headers=headers),
        anon_api.post(f"/orders/{pedido}/cancel", headers=headers),
        anon_api.patch(f"/orders/{pedido}/status", json={"status": "preparing"}, headers=headers),
        anon_api.get("/orders", headers=headers),
    ):
        assert r.status_code == 401
    status = conn.execute("SELECT status FROM customer_order WHERE id = %s", (pedido,)).fetchone()[0]
    assert status == "pending"


# ---------------------------------------------------------------- chamada do tablet
def test_chamada_do_tablet_usa_a_mesa_do_token(anon_api, make_device, login_as):
    numero, headers = make_device()
    r = anon_api.post("/device/calls", json={"kind": "bill", "note": "so a conta"}, headers=headers)
    assert r.status_code == 201
    assert r.json()["table_number"] == numero
    assert r.json()["kind"] == "bill"
    # o balcão (staff) enxerga a chamada
    lista = anon_api.get("/calls", headers=login_as("staff")).json()
    assert [c["table_number"] for c in lista] == [numero]


def test_chamada_aceita_corpo_vazio_e_ignora_numero_de_mesa_no_corpo(anon_api, make_device):
    numero, headers = make_device()
    outra, _ = make_device()
    r = anon_api.post("/device/calls", json={"table_number": outra}, headers=headers)
    assert r.status_code == 201
    assert r.json()["table_number"] == numero
    assert r.json()["kind"] == "assist"


def test_segunda_chamada_igual_da_409(anon_api, make_device):
    _, headers = make_device()
    assert anon_api.post("/device/calls", json={"kind": "assist"}, headers=headers).status_code == 201
    r = anon_api.post("/device/calls", json={"kind": "assist"}, headers=headers)
    assert r.status_code == 409
    assert r.json()["detail"] == "Já existe uma chamada pendente desta mesa para este tipo"


def test_chamadas_de_tipos_diferentes_convivem(anon_api, make_device):
    _, headers = make_device()
    assert anon_api.post("/device/calls", json={"kind": "assist"}, headers=headers).status_code == 201
    assert anon_api.post("/device/calls", json={"kind": "bill"}, headers=headers).status_code == 201


def test_nota_da_chamada_com_mais_de_200_caracteres_da_422(anon_api, make_device):
    _, headers = make_device()
    r = anon_api.post("/device/calls", json={"note": "x" * 201}, headers=headers)
    assert r.status_code == 422
