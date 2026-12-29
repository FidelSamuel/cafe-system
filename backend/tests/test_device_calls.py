"""Tablet: saber se a chamada da mesa ainda está à espera ou se já foi atendida."""


def chamar(anon_api, headers, tipo="assist"):
    r = anon_api.post("/device/calls", json={"kind": tipo}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def por_atender(anon_api, headers):
    r = anon_api.get("/device/calls", headers=headers)
    assert r.status_code == 200, r.text
    return [(c["id"], c["kind"]) for c in r.json()]


def test_sem_chamadas_a_lista_vem_vazia(anon_api, make_device):
    _, headers = make_device()
    assert por_atender(anon_api, headers) == []


def test_mostra_as_chamadas_por_atender(anon_api, make_device):
    _, headers = make_device()
    ajuda = chamar(anon_api, headers)
    conta = chamar(anon_api, headers, "bill")
    assert por_atender(anon_api, headers) == [(ajuda, "assist"), (conta, "bill")]


def test_quando_o_balcao_atende_a_chamada_sai(anon_api, make_device, login_as):
    _, headers = make_device()
    ajuda = chamar(anon_api, headers)
    conta = chamar(anon_api, headers, "bill")
    r = anon_api.post(f"/calls/{ajuda}/attend", headers=login_as("staff"))
    assert r.status_code == 200
    assert por_atender(anon_api, headers) == [(conta, "bill")]


def test_nao_mostra_chamadas_de_outra_mesa(anon_api, make_device):
    _, headers = make_device()
    _, outra = make_device()
    chamar(anon_api, outra)
    assert por_atender(anon_api, headers) == []


def test_chamar_outra_vez_nao_muda_a_hora_da_primeira(anon_api, conn, make_device):
    _, headers = make_device()
    ajuda = chamar(anon_api, headers)
    antiga = conn.execute(
        "UPDATE waiter_call SET created_at = now() - interval '7 minutes' "
        "WHERE id = %s RETURNING created_at",
        (ajuda,),
    ).fetchone()[0]
    # O 409 estraga a transação do teste, que é uma só: volta-se ao ponto anterior.
    conn.execute("SAVEPOINT antes_de_repetir")
    r = anon_api.post("/device/calls", json={"kind": "assist"}, headers=headers)
    assert r.status_code == 409
    conn.execute("ROLLBACK TO SAVEPOINT antes_de_repetir")
    depois = conn.execute(
        "SELECT created_at FROM waiter_call WHERE id = %s", (ajuda,)
    ).fetchone()[0]
    assert depois == antiga
    assert len(por_atender(anon_api, headers)) == 1
