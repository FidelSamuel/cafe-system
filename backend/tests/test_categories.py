"""Categorias do cardápio: gestão, realocação de itens e menu público."""
import pytest


def criar_categoria(api, nome="Doces", **extras):
    resposta = api.post("/categories", json={"name_pt": nome, **extras})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def criar_item(conn, nome="Éclair", categoria=None, ativo=True, disponivel=True):
    return conn.execute(
        "INSERT INTO menu_item (name_pt, price, category_id, active, available) "
        "VALUES (%s, 1.50, %s, %s, %s) RETURNING id",
        (nome, categoria, ativo, disponivel),
    ).fetchone()[0]


def categoria_do_item(conn, item_id):
    return conn.execute(
        "SELECT category_id FROM menu_item WHERE id = %s", (item_id,)
    ).fetchone()[0]


def existe(conn, categoria_id):
    return conn.execute(
        "SELECT 1 FROM category WHERE id = %s", (categoria_id,)
    ).fetchone() is not None


# ---------- criar ----------

def test_cria_categoria_completa(api):
    criada = criar_categoria(
        api, "Bebidas frias", name_en="Cold drinks", name_es="Bebidas frías", sort_order=5
    )
    assert criada.pop("id") > 0
    assert criada == {
        "name_pt": "Bebidas frias",
        "name_en": "Cold drinks",
        "name_es": "Bebidas frías",
        "sort_order": 5,
        "item_count": 0,
        "auto_translated": [],
    }


def test_cria_categoria_so_com_o_nome(api):
    criada = criar_categoria(api, "  Açaí  ")
    assert criada["name_pt"] == "Açaí"
    assert criada["name_en"] is None
    assert criada["name_es"] is None
    assert criada["sort_order"] == 0


@pytest.mark.parametrize(
    "corpo",
    [
        {},
        {"name_pt": ""},
        {"name_pt": "   "},
        {"name_pt": "x" * 61},
        {"name_pt": "Doces", "name_en": "x" * 61},
        {"name_pt": "Doces", "sort_order": -1},
        {"name_pt": "Doces", "sort_order": 1001},
    ],
)
def test_dados_invalidos_retornam_422(api, corpo):
    assert api.post("/categories", json=corpo).status_code == 422


@pytest.mark.parametrize("nome", ["Doces", "doces", " DOCES "])
def test_nome_repetido_retorna_409(api, nome):
    criar_categoria(api, "Doces")
    resposta = api.post("/categories", json={"name_pt": nome})
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "Já existe uma categoria com esse nome"


# ---------- listar ----------

def test_lista_pela_ordem_escolhida_e_depois_pelo_nome(api):
    criar_categoria(api, "Zeta", sort_order=1)
    criar_categoria(api, "Beta", sort_order=2)
    criar_categoria(api, "Alfa", sort_order=2)
    nomes = [c["name_pt"] for c in api.get("/categories").json()]
    assert nomes == ["Zeta", "Alfa", "Beta"]


def test_conta_so_os_itens_ativos(api, conn):
    doces = criar_categoria(api)["id"]
    criar_item(conn, "Ativo", doces)
    criar_item(conn, "Esgotado", doces, disponivel=False)
    criar_item(conn, "Arquivado", doces, ativo=False)
    assert api.get("/categories").json()[0]["item_count"] == 2


# ---------- editar ----------

def test_edita_categoria_e_mantem_os_itens(api, conn):
    doces = criar_categoria(api, "Doces", name_en="Sweets")["id"]
    item = criar_item(conn, categoria=doces)
    resposta = api.put(f"/categories/{doces}", json={"name_pt": "Doçaria", "sort_order": 3})
    assert resposta.status_code == 200
    assert resposta.json() == {
        "id": doces,
        "name_pt": "Doçaria",
        "name_en": None,
        "name_es": None,
        "sort_order": 3,
        "item_count": 1,
        "auto_translated": [],
    }
    assert categoria_do_item(conn, item) == doces


def test_pode_guardar_sem_mudar_o_nome(api):
    doces = criar_categoria(api, "Doces")["id"]
    resposta = api.put(f"/categories/{doces}", json={"name_pt": "doces", "sort_order": 9})
    assert resposta.status_code == 200
    assert resposta.json()["name_pt"] == "doces"


def test_editar_para_nome_de_outra_retorna_409(api):
    criar_categoria(api, "Doces")
    salgados = criar_categoria(api, "Salgados")["id"]
    resposta = api.put(f"/categories/{salgados}", json={"name_pt": "DOCES"})
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "Já existe uma categoria com esse nome"


def test_editar_inexistente_retorna_404(api):
    resposta = api.put("/categories/999999", json={"name_pt": "Doces"})
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Categoria não encontrada"


# ---------- apagar e realocar ----------

def test_apaga_categoria_vazia(api, conn):
    doces = criar_categoria(api)["id"]
    resposta = api.delete(f"/categories/{doces}")
    assert resposta.status_code == 204
    assert resposta.content == b""
    assert not existe(conn, doces)


def test_apagar_com_itens_sem_destino_retorna_409_e_nao_muda_nada(api, conn):
    doces = criar_categoria(api)["id"]
    item = criar_item(conn, categoria=doces)
    resposta = api.delete(f"/categories/{doces}")
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "A categoria tem itens: escolha para onde os mover"
    assert existe(conn, doces)
    assert categoria_do_item(conn, item) == doces


def test_apagar_com_destino_move_todos_os_itens(api, conn):
    doces = criar_categoria(api, "Doces")["id"]
    bolos = criar_categoria(api, "Bolos")["id"]
    salgados = criar_categoria(api, "Salgados")["id"]
    ativo = criar_item(conn, "Ativo", doces)
    arquivado = criar_item(conn, "Arquivado", doces, ativo=False)
    de_fora = criar_item(conn, "Rissol", salgados)
    sem_categoria = criar_item(conn, "Solto")

    resposta = api.delete(f"/categories/{doces}", params={"move_to": bolos})

    assert resposta.status_code == 204
    assert not existe(conn, doces)
    assert categoria_do_item(conn, ativo) == bolos
    assert categoria_do_item(conn, arquivado) == bolos
    assert categoria_do_item(conn, de_fora) == salgados
    assert categoria_do_item(conn, sem_categoria) is None


def test_so_com_itens_arquivados_pode_apagar_sem_destino(api, conn):
    doces = criar_categoria(api)["id"]
    arquivado = criar_item(conn, categoria=doces, ativo=False)
    assert api.delete(f"/categories/{doces}").status_code == 204
    assert categoria_do_item(conn, arquivado) is None


def test_destino_inexistente_retorna_422_e_nao_muda_nada(api, conn):
    doces = criar_categoria(api)["id"]
    item = criar_item(conn, categoria=doces)
    resposta = api.delete(f"/categories/{doces}", params={"move_to": 999999})
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Categoria de destino não encontrada"
    assert existe(conn, doces)
    assert categoria_do_item(conn, item) == doces


def test_destino_igual_a_propria_categoria_retorna_422(api, conn):
    doces = criar_categoria(api)["id"]
    item = criar_item(conn, categoria=doces)
    resposta = api.delete(f"/categories/{doces}", params={"move_to": doces})
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "O destino tem de ser outra categoria"
    assert categoria_do_item(conn, item) == doces


def test_apagar_inexistente_retorna_404(api):
    resposta = api.delete("/categories/999999")
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Categoria não encontrada"


# ---------- mudar a categoria de um item ----------

def test_muda_a_categoria_de_um_item(api, conn):
    doces = criar_categoria(api, "Doces")["id"]
    bolos = criar_categoria(api, "Bolos")["id"]
    item = criar_item(conn, categoria=doces)
    outro = criar_item(conn, "Outro", doces)
    resposta = api.put(f"/menu-items/{item}/category", json={"category_id": bolos})
    assert resposta.status_code == 200
    assert resposta.json()["id"] == item
    assert resposta.json()["category_id"] == bolos
    assert categoria_do_item(conn, outro) == doces


def test_tira_o_item_da_categoria(api, conn):
    item = criar_item(conn, categoria=criar_categoria(api)["id"])
    resposta = api.put(f"/menu-items/{item}/category", json={"category_id": None})
    assert resposta.status_code == 200
    assert resposta.json()["category_id"] is None


def test_mudar_categoria_exige_o_campo(api, conn):
    doces = criar_categoria(api)["id"]
    item = criar_item(conn, categoria=doces)
    assert api.put(f"/menu-items/{item}/category", json={}).status_code == 422
    assert categoria_do_item(conn, item) == doces


@pytest.mark.parametrize("destino", [999999, 99999999999])
def test_mudar_para_categoria_inexistente_retorna_422(api, conn, destino):
    doces = criar_categoria(api)["id"]
    item = criar_item(conn, categoria=doces)
    resposta = api.put(f"/menu-items/{item}/category", json={"category_id": destino})
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Categoria inexistente"
    assert categoria_do_item(conn, item) == doces


def test_mudar_categoria_de_item_inexistente_ou_arquivado_retorna_404(api, conn):
    doces = criar_categoria(api)["id"]
    arquivado = criar_item(conn, ativo=False)
    for item in (999999, arquivado):
        resposta = api.put(f"/menu-items/{item}/category", json={"category_id": doces})
        assert resposta.status_code == 404
        assert resposta.json()["detail"] == "Item não encontrado"


# ---------- menu público ----------

def test_menu_publico_mostra_a_categoria_nos_tres_idiomas(api, conn):
    doces = criar_categoria(
        api, "Doces", name_en="Sweets", name_es="Dulces", sort_order=1
    )["id"]
    criar_item(conn, categoria=doces)
    assert api.get("/public/menu").json()[0]["category"] == {
        "id": doces,
        "name_pt": "Doces",
        "name_en": "Sweets",
        "name_es": "Dulces",
        "sort_order": 1,
    }


def test_item_sem_categoria_continua_no_menu_publico(api, conn):
    item = criar_item(conn)
    menu = api.get("/public/menu").json()
    assert [i["id"] for i in menu] == [item]
    assert menu[0]["category"] is None
