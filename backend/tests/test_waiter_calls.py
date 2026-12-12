def criar_mesa(api, numero):
    api.post("/tables", json={"number": numero})


def chamar(api, mesa, tipo="assist"):
    return api.post(f"/tables/{mesa}/calls", json={"kind": tipo})


def test_cria_chamada_pendente(api):
    criar_mesa(api, 3)
    resposta = chamar(api, 3)
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["table_number"] == 3
    assert corpo["kind"] == "assist"
    assert corpo["status"] == "pending"
    assert corpo["attended_at"] is None


def test_chamada_em_mesa_inexistente_retorna_404(api):
    resposta = chamar(api, 99)
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Mesa não encontrada"


def test_chamada_pendente_repetida_retorna_409(api):
    criar_mesa(api, 3)
    chamar(api, 3)
    resposta = chamar(api, 3)
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "Já existe uma chamada pendente desta mesa para este tipo"


def test_tipos_diferentes_na_mesma_mesa_sao_permitidos(api):
    criar_mesa(api, 3)
    assert chamar(api, 3, "assist").status_code == 201
    assert chamar(api, 3, "bill").status_code == 201


def test_mesas_diferentes_nao_se_bloqueiam(api):
    criar_mesa(api, 1)
    criar_mesa(api, 2)
    assert chamar(api, 1).status_code == 201
    assert chamar(api, 2).status_code == 201


def test_tipo_invalido_retorna_422(api):
    criar_mesa(api, 3)
    resposta = api.post("/tables/3/calls", json={"kind": "dancar"})
    assert resposta.status_code == 422


def test_lista_so_as_pendentes_da_mais_antiga_para_a_mais_nova(api):
    for numero in (1, 2, 3):
        criar_mesa(api, numero)
    primeira = chamar(api, 1).json()["id"]
    chamar(api, 2)
    chamar(api, 3)
    api.post(f"/calls/{primeira}/attend")
    resposta = api.get("/calls")
    assert resposta.status_code == 200
    assert [c["table_number"] for c in resposta.json()] == [2, 3]


def test_lista_de_atendidas(api):
    criar_mesa(api, 1)
    chamada = chamar(api, 1).json()["id"]
    api.post(f"/calls/{chamada}/attend")
    resposta = api.get("/calls", params={"status": "attended"})
    assert [c["id"] for c in resposta.json()] == [chamada]


def test_atender_muda_o_status_e_libera_uma_nova_chamada(api):
    criar_mesa(api, 3)
    chamada = chamar(api, 3).json()["id"]
    resposta = api.post(f"/calls/{chamada}/attend")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "attended"
    assert resposta.json()["attended_at"] is not None
    assert chamar(api, 3).status_code == 201


def test_atender_duas_vezes_retorna_409(api):
    criar_mesa(api, 3)
    chamada = chamar(api, 3).json()["id"]
    api.post(f"/calls/{chamada}/attend")
    resposta = api.post(f"/calls/{chamada}/attend")
    assert resposta.status_code == 409
    assert resposta.json()["detail"] == "A chamada já foi atendida"


def test_atender_chamada_inexistente_retorna_404(api):
    resposta = api.post("/calls/999999/attend")
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Chamada não encontrada"
