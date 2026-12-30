"""Contrato da gestão de contas (só o admin)."""
SENHA_DE_TESTE = "senha-de-teste-123"  # a mesma do conftest.py

SENHA_NOVA = "uma-senha-bem-longa"


def test_admin_cria_conta_staff_que_consegue_entrar(anon_api, login_as):
    admin = login_as("admin")
    r = anon_api.post(
        "/users",
        json={"email": "Balcao@Cafe.test", "password": SENHA_NOVA, "role": "staff"},
        headers=admin,
    )
    assert r.status_code == 201
    corpo = r.json()
    assert set(corpo) == {"id", "name", "email", "role", "active"}
    assert corpo["email"] == "balcao@cafe.test"
    assert corpo["role"] == "staff" and corpo["active"] is True

    entrar = anon_api.post(
        "/auth/login", json={"email": "balcao@cafe.test", "password": SENHA_NOVA}
    )
    assert entrar.status_code == 200
    assert entrar.json()["role"] == "staff"


def test_email_repetido_com_outras_maiusculas_da_409(anon_api, login_as, make_user):
    admin = login_as("admin")
    make_user(email="balcao@cafe.test")
    r = anon_api.post(
        "/users",
        json={"email": "BALCAO@cafe.test", "password": SENHA_NOVA, "role": "staff"},
        headers=admin,
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "Já existe uma conta com esse e-mail"


def test_senha_com_menos_de_12_caracteres_da_422(anon_api, login_as):
    r = anon_api.post(
        "/users",
        json={"email": "b@cafe.test", "password": "x" * 11, "role": "staff"},
        headers=login_as("admin"),
    )
    assert r.status_code == 422


def test_papel_inexistente_da_422(anon_api, login_as):
    r = anon_api.post(
        "/users",
        json={"email": "b@cafe.test", "password": SENHA_NOVA, "role": "dono"},
        headers=login_as("admin"),
    )
    assert r.status_code == 422


def test_email_invalido_da_422(anon_api, login_as):
    r = anon_api.post(
        "/users",
        json={"email": "sem-arroba", "password": SENHA_NOVA, "role": "staff"},
        headers=login_as("admin"),
    )
    assert r.status_code == 422


def test_lista_de_contas_nao_mostra_hash(anon_api, login_as):
    r = anon_api.get("/users", headers=login_as("admin"))
    assert r.status_code == 200
    assert len(r.json()) >= 1
    for conta in r.json():
        assert set(conta) == {"id", "name", "email", "role", "active"}


def test_staff_nao_cria_conta(anon_api, login_as, conn):
    r = anon_api.post(
        "/users",
        json={"email": "intruso@cafe.test", "password": SENHA_NOVA, "role": "admin"},
        headers=login_as("staff"),
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Sem permissão para esta ação"
    existe = conn.execute(
        "SELECT 1 FROM app_user WHERE email = 'intruso@cafe.test'"
    ).fetchone()
    assert existe is None


def test_desativar_derruba_as_sessoes_e_impede_novo_login(anon_api, login_as, make_user, conn):
    admin = login_as("admin")
    staff_id = make_user(email="saiu@cafe.test")
    token = anon_api.post(
        "/auth/login", json={"email": "saiu@cafe.test", "password": SENHA_DE_TESTE}
    ).json()["token"]

    r = anon_api.post(f"/users/{staff_id}/deactivate", headers=admin)
    assert r.status_code == 200
    assert r.json()["active"] is False

    sessoes = conn.execute(
        "SELECT count(*) FROM auth_session WHERE user_id = %s", (staff_id,)
    ).fetchone()[0]
    assert sessoes == 0
    assert anon_api.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    novo = anon_api.post(
        "/auth/login", json={"email": "saiu@cafe.test", "password": SENHA_DE_TESTE}
    )
    assert novo.status_code == 401


def test_admin_nao_desativa_a_propria_conta(anon_api, login_as):
    admin = login_as("admin")
    meu_id = anon_api.get("/auth/me", headers=admin).json()["id"]
    r = anon_api.post(f"/users/{meu_id}/deactivate", headers=admin)
    assert r.status_code == 409
    assert r.json()["detail"] == "Não pode desativar a própria conta"
    assert anon_api.get("/auth/me", headers=admin).status_code == 200


def test_desativar_conta_inexistente_da_404(anon_api, login_as):
    r = anon_api.post("/users/999999/deactivate", headers=login_as("admin"))
    assert r.status_code == 404
    assert r.json()["detail"] == "Conta não encontrada"
