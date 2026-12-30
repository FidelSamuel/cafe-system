"""Eventos: o público vê os da semana ou do mês; só o admin cadastra, edita e apaga."""
from datetime import date, timedelta

CAMPOS_PUBLICOS = {
    "id", "title_pt", "title_en", "title_es", "description_pt", "description_en",
    "description_es", "event_date", "event_time", "image_url",
}


def hoje(conn) -> date:
    """O 'hoje' do café (Lisboa), igual ao que a API usa."""
    return conn.execute("SELECT (now() AT TIME ZONE 'Europe/Lisbon')::date").fetchone()[0]


def evento_no_banco(conn, titulo, dias, hora=None, published=True):
    return conn.execute(
        "INSERT INTO event (title_pt, event_date, event_time, published) "
        "VALUES (%s, %s, %s, %s) RETURNING id",
        (titulo, hoje(conn) + timedelta(days=dias), hora, published),
    ).fetchone()[0]


def titulos(resposta):
    assert resposta.status_code == 200, resposta.text
    return [e["title_pt"] for e in resposta.json()]


# ---------------------------------------------------------------- público
def test_semana_vai_de_hoje_ate_daqui_a_6_dias(anon_api, conn):
    evento_no_banco(conn, "ontem", -1)
    evento_no_banco(conn, "hoje", 0)
    evento_no_banco(conn, "dia6", 6)
    evento_no_banco(conn, "dia7", 7)
    assert titulos(anon_api.get("/public/events")) == ["hoje", "dia6"]
    assert titulos(anon_api.get("/public/events?range=week")) == ["hoje", "dia6"]


def test_mes_vai_de_hoje_ate_daqui_a_29_dias(anon_api, conn):
    evento_no_banco(conn, "ontem", -1)
    evento_no_banco(conn, "dia7", 7)
    evento_no_banco(conn, "dia29", 29)
    evento_no_banco(conn, "dia30", 30)
    assert titulos(anon_api.get("/public/events?range=month")) == ["dia7", "dia29"]


def test_evento_nao_publicado_nao_aparece_para_o_publico(anon_api, conn):
    evento_no_banco(conn, "rascunho", 1, published=False)
    evento_no_banco(conn, "oficial", 1)
    assert titulos(anon_api.get("/public/events")) == ["oficial"]


def test_ordem_por_data_depois_hora_e_sem_hora_por_ultimo(anon_api, conn):
    from datetime import time
    evento_no_banco(conn, "dia2-tarde", 2, time(18, 0))
    evento_no_banco(conn, "dia1", 1)
    evento_no_banco(conn, "dia2-manha", 2, time(9, 30))
    evento_no_banco(conn, "dia2-sem-hora", 2)
    assert titulos(anon_api.get("/public/events")) == [
        "dia1", "dia2-manha", "dia2-tarde", "dia2-sem-hora",
    ]


def test_evento_publico_tem_so_os_campos_certos(anon_api, conn):
    evento_no_banco(conn, "x", 1)
    corpo = anon_api.get("/public/events").json()[0]
    assert set(corpo) == CAMPOS_PUBLICOS


def test_periodo_invalido_da_422(anon_api):
    assert anon_api.get("/public/events?range=ano").status_code == 422


def test_lista_vazia_quando_nao_ha_eventos(anon_api):
    r = anon_api.get("/public/events")
    assert r.status_code == 200
    assert r.json() == []


# ---------------------------------------------------------------- admin
def corpo_valido(**extra):
    base = {
        "title_pt": "Noite de jazz",
        "title_en": "Jazz night",
        "description_pt": "Música ao vivo",
        "event_date": str(date.today() + timedelta(days=3)),
        "event_time": "20:30:00",
        "image_url": "https://exemplo.pt/jazz.jpg",
    }
    return {**base, **extra}


def test_admin_cria_evento_e_ele_aparece_para_o_publico(anon_api, login_as, conn):
    admin = login_as("admin")
    r = anon_api.post("/events", json=corpo_valido(event_date=str(hoje(conn) + timedelta(days=3))), headers=admin)
    assert r.status_code == 201
    criado = r.json()
    assert set(criado) == CAMPOS_PUBLICOS | {"published", "auto_translated"}
    assert criado["title_pt"] == "Noite de jazz"
    assert criado["published"] is True
    assert criado["event_time"] == "20:30:00"
    assert titulos(anon_api.get("/public/events")) == ["Noite de jazz"]


def test_titulo_com_espacos_nas_pontas_e_cortado(anon_api, login_as):
    r = anon_api.post("/events", json=corpo_valido(title_pt="  Jazz  "), headers=login_as("admin"))
    assert r.status_code == 201
    assert r.json()["title_pt"] == "Jazz"


def test_dados_invalidos_dao_422(anon_api, login_as):
    admin = login_as("admin")
    invalidos = [
        corpo_valido(title_pt=""),
        corpo_valido(title_pt="   "),
        corpo_valido(title_pt="x" * 121),
        corpo_valido(description_pt="x" * 1001),
        corpo_valido(event_date="31/12/2026"),
        corpo_valido(event_time="25:00"),
        corpo_valido(image_url="javascript:alert(1)"),
        corpo_valido(image_url="ftp://exemplo.pt/a.jpg"),
        {k: v for k, v in corpo_valido().items() if k != "title_pt"},
        {k: v for k, v in corpo_valido().items() if k != "event_date"},
    ]
    for corpo in invalidos:
        r = anon_api.post("/events", json=corpo, headers=admin)
        assert r.status_code == 422, corpo


def test_admin_ve_todos_inclusive_rascunhos_e_passados(anon_api, login_as, conn):
    evento_no_banco(conn, "passado", -10)
    evento_no_banco(conn, "rascunho", 5, published=False)
    evento_no_banco(conn, "futuro", 40)
    lista = anon_api.get("/events", headers=login_as("admin")).json()
    assert [e["title_pt"] for e in lista] == ["passado", "rascunho", "futuro"]
    assert lista[1]["published"] is False


def test_put_substitui_o_evento_e_despublicar_o_esconde(anon_api, login_as, conn):
    admin = login_as("admin")
    evento = evento_no_banco(conn, "antes", 2)
    novo = corpo_valido(title_pt="depois", event_date=str(hoje(conn) + timedelta(days=2)), published=False)
    r = anon_api.put(f"/events/{evento}", json=novo, headers=admin)
    assert r.status_code == 200
    assert r.json()["title_pt"] == "depois"
    assert r.json()["published"] is False
    assert anon_api.get("/public/events").json() == []


def test_put_e_delete_de_evento_inexistente_dao_404(anon_api, login_as):
    admin = login_as("admin")
    for r in (
        anon_api.put("/events/999999", json=corpo_valido(), headers=admin),
        anon_api.delete("/events/999999", headers=admin),
    ):
        assert r.status_code == 404
        assert r.json()["detail"] == "Evento não encontrado"


def test_delete_apaga_o_evento(anon_api, login_as, conn):
    admin = login_as("admin")
    evento = evento_no_banco(conn, "apagar", 2)
    assert anon_api.delete(f"/events/{evento}", headers=admin).status_code == 204
    assert anon_api.get("/events", headers=admin).json() == []


def test_staff_nao_gere_eventos_e_nada_muda(anon_api, login_as, conn):
    staff = login_as("staff")
    evento = evento_no_banco(conn, "original", 2)
    for r in (
        anon_api.post("/events", json=corpo_valido(), headers=staff),
        anon_api.put(f"/events/{evento}", json=corpo_valido(title_pt="hack"), headers=staff),
        anon_api.delete(f"/events/{evento}", headers=staff),
    ):
        assert r.status_code == 403
    titulo = conn.execute("SELECT title_pt FROM event WHERE id = %s", (evento,)).fetchone()
    assert titulo[0] == "original"
