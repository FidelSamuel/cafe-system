"""Tradução automática. O DeepL é sempre fingido: nenhum teste sai para a internet."""
import httpx
import pytest
from fastapi import BackgroundTasks

from app import deepl, translation
from app.deepl import TraducaoFalhou, traduzir
from app.translation import agendar_traducao, procurar_faltas, traduzir_faltas


class TradutorFingido:
    def __init__(self):
        self.pedidos = []

    def __call__(self, textos, idioma, contexto):
        self.pedidos.append((list(textos), idioma, contexto))
        return [f"[{idioma}] {t}" for t in textos]


@pytest.fixture(autouse=True)
def base_limpa(conn):
    # Dentro da transação do teste: no fim, tudo volta ao que era.
    conn.execute("UPDATE menu_item SET active = FALSE")
    conn.execute("DELETE FROM event")
    conn.execute("UPDATE menu_item SET category_id = NULL")
    conn.execute("DELETE FROM category")


@pytest.fixture
def tradutor():
    return TradutorFingido()


ITEM = {
    "name_pt": "Bolo de cenoura",
    "description_pt": "Com chocolate",
    "category_id": None,
    "price": "2.00",
    "stock_mode": "none",
    "image_url": None,
    "allergens": [],
    "allergen_free": False,
}


def criar(api, **mudar):
    resposta = api.post("/menu-items", json={**ITEM, **mudar})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def ver(api, item_id):
    return api.get(f"/menu-items/{item_id}").json()


def editar(api, item, **mudar):
    corpo = {c: item[c] for c in ITEM} | {
        c: item[c]
        for c in ("name_en", "name_es", "description_en", "description_es")
    }
    resposta = api.put(f"/menu-items/{item['id']}", json={**corpo, **mudar})
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


TODAS = ["description_en", "description_es", "name_en", "name_es"]


def test_traduz_o_que_falta_e_marca_como_automatico(api, conn, tradutor):
    item = criar(api)
    assert item["auto_translated"] == []
    assert traduzir_faltas(conn, tradutor) == 4
    depois = ver(api, item["id"])
    assert depois["name_en"] == "[en] Bolo de cenoura"
    assert depois["description_es"] == "[es] Com chocolate"
    assert sorted(depois["auto_translated"]) == TODAS
    assert procurar_faltas(conn) == []


def test_nunca_mexe_no_que_uma_pessoa_escreveu(api, conn, tradutor):
    item = criar(api, name_en="Carrot cake")
    traduzir_faltas(conn, tradutor)
    depois = ver(api, item["id"])
    assert depois["name_en"] == "Carrot cake"
    assert "name_en" not in depois["auto_translated"]
    # Nem quando o português muda.
    editado = editar(api, depois, name_pt="Bolo de cenoura caseiro")
    assert editado["name_en"] == "Carrot cake"


def test_corrigir_uma_traducao_torna_a_da_pessoa(api, conn, tradutor):
    item = criar(api)
    traduzir_faltas(conn, tradutor)
    editado = editar(api, ver(api, item["id"]), name_en="Carrot cake")
    assert "name_en" not in editado["auto_translated"]
    assert "name_es" in editado["auto_translated"]
    traduzir_faltas(conn, tradutor)
    assert ver(api, item["id"])["name_en"] == "Carrot cake"


def test_mudar_o_portugues_refaz_so_essa_traducao(api, conn, tradutor):
    item = criar(api)
    traduzir_faltas(conn, tradutor)
    editado = editar(api, ver(api, item["id"]), name_pt="Bolo de laranja")
    # Nunca fica à vista uma tradução do nome antigo.
    assert editado["name_en"] is None and editado["name_es"] is None
    assert editado["description_en"] == "[en] Com chocolate"
    tradutor.pedidos.clear()
    assert traduzir_faltas(conn, tradutor) == 2
    assert [p[0] for p in tradutor.pedidos] == [["Bolo de laranja"]] * 2
    assert sorted(ver(api, item["id"])["auto_translated"]) == TODAS


def test_mudar_so_o_preco_nao_mexe_nas_traducoes(api, conn, tradutor):
    item = criar(api)
    traduzir_faltas(conn, tradutor)
    editado = editar(api, ver(api, item["id"]), price="3.00")
    assert editado["name_en"] == "[en] Bolo de cenoura"
    assert sorted(editado["auto_translated"]) == TODAS


def test_apagar_uma_traducao_pede_outra(api, conn, tradutor):
    item = criar(api, name_en="Errado")
    traduzir_faltas(conn, tradutor)
    editado = editar(api, ver(api, item["id"]), name_en="")
    assert editado["name_en"] is None
    traduzir_faltas(conn, tradutor)
    assert ver(api, item["id"])["name_en"] == "[en] Bolo de cenoura"


def test_apagar_a_descricao_portuguesa_apaga_a_traducao(api, conn, tradutor):
    item = criar(api)
    traduzir_faltas(conn, tradutor)
    editado = editar(api, ver(api, item["id"]), description_pt=None)
    assert editado["description_en"] is None
    assert traduzir_faltas(conn, tradutor) == 0


def test_se_o_texto_mudar_a_meio_a_traducao_velha_nao_entra(api, conn):
    item = criar(api, description_pt=None)

    def lento(textos, idioma, contexto):
        conn.execute(
            "UPDATE menu_item SET name_pt = 'Outro' WHERE id = %s", (item["id"],)
        )
        return ["velha"] * len(textos)

    traduzir_faltas(conn, lento)
    assert ver(api, item["id"])["name_en"] is None


def test_se_alguem_escrever_a_meio_ganha_a_pessoa(api, conn):
    item = criar(api, description_pt=None, name_es="Tarta")

    def lento(textos, idioma, contexto):
        conn.execute(
            "UPDATE menu_item SET name_en = 'Pessoa' WHERE id = %s", (item["id"],)
        )
        return ["máquina"] * len(textos)

    traduzir_faltas(conn, lento)
    depois = ver(api, item["id"])
    assert depois["name_en"] == "Pessoa"
    assert depois["auto_translated"] == []


def test_nomes_conhecidos_nao_vao_ao_tradutor(api, conn, tradutor):
    item = criar(api, name_pt="Galão", description_pt=None)
    assert traduzir_faltas(conn, tradutor) == 2
    assert tradutor.pedidos == []
    assert ver(api, item["id"])["name_en"] == "Galão (tall milky coffee)"


def test_retirados_nao_gastam_o_limite(api, conn, tradutor):
    item = criar(api)
    api.post(f"/menu-items/{item['id']}/archive")
    assert traduzir_faltas(conn, tradutor) == 0


def test_categorias(api, conn, tradutor):
    nova = api.post("/categories", json={"name_pt": "Doces"}).json()
    traduzir_faltas(conn, tradutor)
    [categoria] = api.get("/categories").json()
    assert categoria["name_en"] == "[en] Doces"
    assert sorted(categoria["auto_translated"]) == ["name_en", "name_es"]
    mudada = api.put(
        f"/categories/{nova['id']}",
        json={"name_pt": "Bolos", "name_en": "Cakes", "name_es": "[es] Doces"},
    ).json()
    assert (mudada["name_en"], mudada["name_es"]) == ("Cakes", None)
    assert mudada["auto_translated"] == []


def test_eventos_futuros_sim_passados_nao(api, conn, tradutor):
    for titulo, dia in (("Fado", "2099-01-01"), ("Antigo", "2020-01-01")):
        r = api.post("/events", json={"title_pt": titulo, "event_date": dia})
        assert r.status_code == 201 and r.json()["auto_translated"] == []
    assert traduzir_faltas(conn, tradutor) == 2
    antigo, fado = api.get("/events").json()
    assert antigo["title_en"] is None
    assert fado["title_en"] == "[en] Fado"
    corpo = {c: fado[c] for c in fado if c not in ("id", "auto_translated")}
    igual = api.put(f"/events/{fado['id']}", json=corpo).json()
    assert sorted(igual["auto_translated"]) == ["title_en", "title_es"]
    outro = api.put(
        f"/events/{fado['id']}", json={**corpo, "title_pt": "Jazz"}
    ).json()
    assert outro["title_en"] is None and outro["auto_translated"] == []


def test_o_cliente_nao_ve_o_que_foi_automatico(api, conn, tradutor):
    criar(api)
    api.post("/events", json={"title_pt": "Fado", "event_date": "2099-01-01"})
    traduzir_faltas(conn, tradutor)
    assert "auto_translated" not in api.get("/public/menu").text
    assert "auto_translated" not in api.get("/public/events?range=month").text


def test_os_alergenos_nunca_vao_ao_tradutor(api, conn, tradutor):
    criar(api, allergens=["milk"])
    traduzir_faltas(conn, tradutor)
    enviados = [t for textos, _, _ in tradutor.pedidos for t in textos]
    assert sorted(set(enviados)) == ["Bolo de cenoura", "Com chocolate"]


def test_em_lotes_de_50(api, conn, tradutor):
    conn.execute(
        "INSERT INTO menu_item (name_pt, price) "
        "SELECT 'Item ' || i, 1 FROM generate_series(1, 60) i"
    )
    assert traduzir_faltas(conn, tradutor) == 120
    assert [len(p[0]) for p in tradutor.pedidos] == [50, 10, 50, 10]


def test_se_falhar_a_meio_fica_o_que_ja_estava_feito(api, conn):
    item = criar(api, description_pt=None)

    def so_ingles(textos, idioma, contexto):
        if idioma == "es":
            raise TraducaoFalhou("acabou")
        return ["ok"] * len(textos)

    with pytest.raises(TraducaoFalhou):
        traduzir_faltas(conn, so_ingles)
    assert ver(api, item["id"])["name_en"] == "ok"
    assert len(procurar_faltas(conn)) == 1


# --- ligada ou desligada -------------------------------------------------


def test_sem_chave_esta_desligada(api, conn):
    criar(api)
    assert api.get("/translations").json() == {"enabled": False, "missing": 4}
    assert api.post("/translations").status_code == 409
    tarefas = BackgroundTasks()
    agendar_traducao(tarefas)
    assert tarefas.tasks == []


def test_com_chave_guardar_agenda_a_traducao(api, monkeypatch):
    vezes = []
    monkeypatch.setenv("DEEPL_API_KEY", "chave-de-teste:fx")
    monkeypatch.setattr(
        translation, "traduzir_em_segundo_plano", lambda: vezes.append(1)
    )
    item = criar(api)
    editar(api, item, price="3.00")
    api.post("/categories", json={"name_pt": "Doces"})
    api.post("/events", json={"title_pt": "Fado", "event_date": "2099-01-01"})
    assert len(vezes) == 4
    # Um pedido recusado não traduz nada.
    api.post("/categories", json={"name_pt": "Doces"})
    assert len(vezes) == 4
    assert "chave-de-teste" not in api.get("/translations").text


def test_uma_falha_nao_estraga_o_guardar(api, monkeypatch):
    def falhar():
        raise TraducaoFalhou("sem internet")

    monkeypatch.setenv("DEEPL_API_KEY", "chave-de-teste:fx")
    monkeypatch.setattr(translation, "_com_ligacao_propria", falhar)
    criar(api)
    resposta = api.post("/translations")
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "sem internet"


# --- a conversa com o DeepL ----------------------------------------------


@pytest.fixture
def servidor(monkeypatch):
    monkeypatch.setenv("DEEPL_API_KEY", "abc:fx")
    recebido = {}

    def responder(estado, corpo):
        def post(url, headers, json, timeout):
            recebido.update(url=url, headers=headers, json=json)
            return httpx.Response(estado, json=corpo)

        monkeypatch.setattr(deepl.httpx, "post", post)
        return recebido

    return responder


def test_pedido_ao_deepl(servidor):
    recebido = servidor(200, {"translations": [{"text": " Cake "}]})
    assert traduzir(["Bolo"], "en", "Um café") == ["Cake"]
    assert recebido["url"] == "https://api-free.deepl.com/v2/translate"
    assert recebido["headers"]["Authorization"] == "DeepL-Auth-Key abc:fx"
    assert recebido["json"] == {
        "text": ["Bolo"],
        "source_lang": "PT",
        "target_lang": "EN-GB",
        "context": "Um café",
    }


def test_chave_paga_usa_o_outro_endereco(servidor, monkeypatch):
    recebido = servidor(200, {"translations": [{"text": "Cake"}]})
    monkeypatch.setenv("DEEPL_API_KEY", "abc")
    traduzir(["Bolo"], "es", "")
    assert recebido["url"] == "https://api.deepl.com/v2/translate"


@pytest.mark.parametrize(
    "estado, corpo, motivo",
    [
        (403, {}, "chave"),
        (456, {}, "limite"),
        (500, {}, "não respondeu"),
        (200, {"translations": []}, "não respondeu"),
        (200, {"outra": 1}, "não respondeu"),
        (200, [], "não respondeu"),
    ],
)
def test_respostas_mas_viram_um_motivo_claro(servidor, estado, corpo, motivo):
    servidor(estado, corpo)
    with pytest.raises(TraducaoFalhou, match=motivo) as erro:
        traduzir(["Bolo"], "en", "")
    assert "abc:fx" not in str(erro.value)


def test_sem_internet(monkeypatch):
    def post(*args, **kwargs):
        raise httpx.ConnectTimeout("lento")

    monkeypatch.setattr(deepl.httpx, "post", post)
    with pytest.raises(TraducaoFalhou, match="chegar ao DeepL"):
        traduzir(["Bolo"], "en", "")
