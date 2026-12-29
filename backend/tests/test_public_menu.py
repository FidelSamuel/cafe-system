from decimal import Decimal

CHAVES_PUBLICAS = {
    "id", "name_pt", "name_en", "name_es",
    "description_pt", "description_en", "description_es",
    "price", "image_url", "allergens", "allergen_free", "category",
}


def criar_item(conn, nome="Biscoito", preco="1.50", modo="none", disponivel=True, ativo=True, **extras):
    colunas = ["name_pt", "price", "stock_mode", "available", "active"]
    valores = [nome, preco, modo, disponivel, ativo]
    for coluna, valor in extras.items():
        colunas.append(coluna)
        valores.append(valor)
    sql = (
        f"INSERT INTO menu_item ({', '.join(colunas)}) "
        f"VALUES ({', '.join(['%s'] * len(valores))}) RETURNING id"
    )
    return conn.execute(sql, valores).fetchone()[0]


def codigos(lista):
    return [alergeno["code"] for alergeno in lista]


# ---------- GET /allergens ----------

def test_lista_os_14_alergenos_em_ordem_de_codigo(api):
    resposta = api.get("/allergens")
    assert resposta.status_code == 200
    lista = resposta.json()
    assert len(lista) == 14
    assert codigos(lista) == sorted(codigos(lista))
    gluten = next(a for a in lista if a["code"] == "gluten")
    assert gluten["name_pt"] == "Cereais com glúten"
    assert gluten["name_en"] == "Cereals containing gluten"
    assert gluten["name_es"] == "Cereales con gluten"


# ---------- PUT /menu-items/{id}/allergens ----------

def test_define_os_alergenos_de_um_item(api, conn):
    item = criar_item(conn)
    resposta = api.put(f"/menu-items/{item}/allergens", json={"codes": ["milk", "gluten"]})
    assert resposta.status_code == 200
    assert codigos(resposta.json()) == ["gluten", "milk"]


def test_novo_conjunto_substitui_o_anterior(api, conn):
    item = criar_item(conn)
    api.put(f"/menu-items/{item}/allergens", json={"codes": ["milk", "gluten"]})
    resposta = api.put(f"/menu-items/{item}/allergens", json={"codes": ["eggs"]})
    assert codigos(resposta.json()) == ["eggs"]


def test_lista_vazia_limpa_os_alergenos(api, conn):
    item = criar_item(conn)
    api.put(f"/menu-items/{item}/allergens", json={"codes": ["milk"]})
    resposta = api.put(f"/menu-items/{item}/allergens", json={"codes": []})
    assert resposta.status_code == 200
    assert resposta.json() == []


def test_alergeno_inexistente_retorna_422_e_nao_grava_nada(api, conn):
    item = criar_item(conn)
    api.put(f"/menu-items/{item}/allergens", json={"codes": ["milk"]})
    resposta = api.put(f"/menu-items/{item}/allergens", json={"codes": ["eggs", "chocolate"]})
    assert resposta.status_code == 422
    assert "chocolate" in resposta.json()["detail"]
    atuais = conn.execute(
        "SELECT allergen_code FROM menu_item_allergen WHERE menu_item_id = %s", (item,)
    ).fetchall()
    assert [r[0] for r in atuais] == ["milk"]


def test_alergeno_repetido_retorna_422(api, conn):
    item = criar_item(conn)
    resposta = api.put(f"/menu-items/{item}/allergens", json={"codes": ["milk", "milk"]})
    assert resposta.status_code == 422


def test_alergenos_de_item_inexistente_retorna_404(api):
    resposta = api.put("/menu-items/999999/allergens", json={"codes": ["milk"]})
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Item não encontrado"


# ---------- GET /public/menu ----------

def test_cardapio_publico_vazio_retorna_lista_vazia(api):
    resposta = api.get("/public/menu")
    assert resposta.status_code == 200
    assert resposta.json() == []


def test_cardapio_publico_mostra_so_itens_ativos_e_disponiveis(api, conn):
    criar_item(conn, "Cafe")
    criar_item(conn, "Esgotado", disponivel=False)
    criar_item(conn, "Arquivado", ativo=False)
    resposta = api.get("/public/menu")
    assert [i["name_pt"] for i in resposta.json()] == ["Cafe"]


def test_cardapio_publico_em_ordem_alfabetica(api, conn):
    criar_item(conn, "Galao")
    criar_item(conn, "Biscoito")
    criar_item(conn, "Cha")
    nomes = [i["name_pt"] for i in api.get("/public/menu").json()]
    assert nomes == ["Biscoito", "Cha", "Galao"]


def test_cardapio_publico_nao_expoe_dados_internos(api, conn):
    cafe = criar_item(conn, "Cafe", "1.20", "on_demand")
    cafe_em_grao = conn.execute(
        "INSERT INTO ingredient (name, unit) VALUES ('Cafe em grao', 'g') RETURNING id"
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) VALUES (%s, %s, 9)",
        (cafe, cafe_em_grao),
    )
    item = api.get("/public/menu").json()[0]
    assert set(item.keys()) == CHAVES_PUBLICAS
    for proibido in ("stock_mode", "stock_quantity", "recipe", "active", "available", "cost_per_unit"):
        assert proibido not in item


def test_cardapio_publico_traz_os_tres_idiomas_e_o_preco(api, conn):
    criar_item(
        conn, "Biscoito", "1.50",
        name_en="Cookie", name_es="Galleta",
        description_pt="Com chocolate", description_en="With chocolate", description_es="Con chocolate",
    )
    item = api.get("/public/menu").json()[0]
    assert (item["name_pt"], item["name_en"], item["name_es"]) == ("Biscoito", "Cookie", "Galleta")
    assert item["description_en"] == "With chocolate"
    assert Decimal(item["price"]) == Decimal("1.50")


def test_cardapio_publico_traz_os_alergenos_de_cada_item(api, conn):
    biscoito = criar_item(conn, "Biscoito")
    criar_item(conn, "Cafe")
    api.put(f"/menu-items/{biscoito}/allergens", json={"codes": ["milk", "gluten"]})
    itens = {i["name_pt"]: i for i in api.get("/public/menu").json()}
    assert codigos(itens["Biscoito"]["allergens"]) == ["gluten", "milk"]
    assert itens["Biscoito"]["allergens"][0]["name_en"] == "Cereals containing gluten"
    assert itens["Cafe"]["allergens"] == []
