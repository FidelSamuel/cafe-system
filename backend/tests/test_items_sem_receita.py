"""Itens sem receita: escondidos do cliente e avisados no painel do admin.

Regra: um item que controla estoque (stock_mode on_demand ou batch) e não tem
nenhuma linha de receita está INCOMPLETO. Itens 'none' nunca precisam de receita.
"""


def criar_item(conn, nome, modo, **extras):
    colunas = ["name_pt", "price", "stock_mode"] + list(extras)
    valores = [nome, "2.00", modo] + list(extras.values())
    marcas = ", ".join(["%s"] * len(valores))
    return conn.execute(
        f"INSERT INTO menu_item ({', '.join(colunas)}) VALUES ({marcas}) RETURNING id", valores
    ).fetchone()[0]


def criar_ingrediente(conn, nome="Farinha"):
    return conn.execute(
        "INSERT INTO ingredient (name, unit) VALUES (%s, 'g') RETURNING id", (nome,)
    ).fetchone()[0]


def nomes_publicos(api):
    return [i["name_pt"] for i in api.get("/public/menu").json()]


# ---------------- cardápio do cliente ----------------

def test_item_na_hora_sem_receita_fica_escondido_do_cliente(api, conn):
    criar_item(conn, "Galao", "on_demand")
    assert nomes_publicos(api) == []


def test_item_em_lote_sem_receita_fica_escondido_do_cliente(api, conn):
    criar_item(conn, "Bolo", "batch")
    assert nomes_publicos(api) == []


def test_item_que_nao_controla_estoque_aparece_mesmo_sem_receita(api, conn):
    criar_item(conn, "Vinho", "none")
    assert nomes_publicos(api) == ["Vinho"]


def test_ao_cadastrar_a_receita_o_item_aparece(api, conn):
    galao = criar_item(conn, "Galao", "on_demand")
    cafe = criar_ingrediente(conn, "Cafe")
    resposta = api.put(
        f"/menu-items/{galao}/recipe", json={"lines": [{"ingredient_id": cafe, "quantity": "9"}]}
    )
    assert resposta.status_code == 200
    assert nomes_publicos(api) == ["Galao"]


def test_ao_apagar_a_receita_o_item_some_de_novo(api, conn):
    galao = criar_item(conn, "Galao", "on_demand")
    cafe = criar_ingrediente(conn, "Cafe")
    api.put(f"/menu-items/{galao}/recipe", json={"lines": [{"ingredient_id": cafe, "quantity": "9"}]})
    assert nomes_publicos(api) == ["Galao"]
    api.put(f"/menu-items/{galao}/recipe", json={"lines": []})
    assert nomes_publicos(api) == []


def test_incompleto_nao_atrapalha_os_outros_itens(api, conn):
    criar_item(conn, "Agua", "none")
    criar_item(conn, "Galao", "on_demand")
    criar_item(conn, "Cha", "none")
    assert nomes_publicos(api) == ["Agua", "Cha"]


def test_item_completo_mas_indisponivel_ou_arquivado_continua_escondido(api, conn):
    criar_item(conn, "Esgotado", "none", available=False)
    criar_item(conn, "Arquivado", "none", active=False)
    assert nomes_publicos(api) == []


def test_cardapio_publico_continua_aberto_sem_login(anon_api, conn):
    criar_item(conn, "Vinho", "none")
    resposta = anon_api.get("/public/menu")
    assert resposta.status_code == 200
    assert [i["name_pt"] for i in resposta.json()] == ["Vinho"]


# ---------------- aviso no painel do admin ----------------

def test_lista_do_admin_marca_quais_itens_faltam_receita(api, conn):
    criar_item(conn, "A sem receita", "on_demand")
    completo = criar_item(conn, "B com receita", "batch")
    criar_item(conn, "C sem controle", "none")
    farinha = criar_ingrediente(conn)
    api.put(f"/menu-items/{completo}/recipe", json={"lines": [{"ingredient_id": farinha, "quantity": "25"}]})
    itens = {i["name_pt"]: i["missing_recipe"] for i in api.get("/menu-items").json()}
    assert itens == {"A sem receita": True, "B com receita": False, "C sem controle": False}


def test_criar_item_ja_diz_se_falta_receita(api):
    na_hora = api.post("/menu-items", json={"name_pt": "Galao", "price": "1.80", "stock_mode": "on_demand"})
    sem_controle = api.post("/menu-items", json={"name_pt": "Vinho", "price": "4.00", "stock_mode": "none"})
    assert na_hora.status_code == sem_controle.status_code == 201
    assert na_hora.json()["missing_recipe"] is True
    assert sem_controle.json()["missing_recipe"] is False


def test_detalhe_do_item_traz_o_aviso(api, conn):
    galao = criar_item(conn, "Galao", "on_demand")
    assert api.get(f"/menu-items/{galao}").json()["missing_recipe"] is True


def test_guardar_a_receita_devolve_o_item_sem_aviso_e_apagar_traz_de_volta(api, conn):
    galao = criar_item(conn, "Galao", "on_demand")
    cafe = criar_ingrediente(conn, "Cafe")
    com = api.put(f"/menu-items/{galao}/recipe", json={"lines": [{"ingredient_id": cafe, "quantity": "9"}]})
    assert com.json()["missing_recipe"] is False
    sem = api.put(f"/menu-items/{galao}/recipe", json={"lines": []})
    assert sem.json()["missing_recipe"] is True


def test_o_painel_continua_a_ver_os_itens_incompletos(api, conn):
    criar_item(conn, "Galao", "on_demand")
    nomes = [i["name_pt"] for i in api.get("/menu-items").json()]
    assert nomes == ["Galao"]  # escondido do cliente, mas o admin precisa vê-lo para completar


# ---------------- a rede de segurança continua ----------------

def test_pedido_de_item_na_hora_sem_receita_continua_a_dar_409(api, conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (7)")
    galao = criar_item(conn, "Galao", "on_demand")
    resposta = api.post("/orders", json={"table_number": 7, "items": [{"menu_item_id": galao, "quantity": 1}]})
    assert resposta.status_code == 409
    assert conn.execute("SELECT count(*) FROM customer_order").fetchone()[0] == 0


def test_pedido_de_item_em_lote_sem_receita_tambem_da_409(api, conn):
    conn.execute("INSERT INTO cafe_table (number) VALUES (7)")
    bolo = criar_item(conn, "Bolo", "batch")
    resposta = api.post("/orders", json={"table_number": 7, "items": [{"menu_item_id": bolo, "quantity": 1}]})
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "O item Bolo é produzido em lote e não tem receita"
    assert conn.execute("SELECT count(*) FROM customer_order").fetchone()[0] == 0


def test_tablet_nao_pede_item_escondido_mesmo_sabendo_o_id(anon_api, make_device, conn):
    _, headers = make_device()
    galao = criar_item(conn, "Galao", "on_demand")
    bolo = criar_item(conn, "Bolo", "batch")
    for item in (galao, bolo):
        resposta = anon_api.post(
            "/device/orders", json={"items": [{"menu_item_id": item, "quantity": 1}]}, headers=headers
        )
        assert resposta.status_code == 409
        assert resposta.json()["detail"] == "Item indisponível no momento"  # sem revelar o motivo
    assert conn.execute("SELECT count(*) FROM customer_order").fetchone()[0] == 0
    assert conn.execute("SELECT stock_quantity FROM menu_item WHERE id = %s", (bolo,)).fetchone()[0] == 0
