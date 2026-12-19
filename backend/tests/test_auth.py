"""Contrato do login com sessões (token opaco guardado como hash na base)."""
import hashlib

SENHA_DE_TESTE = "senha-de-teste-123"  # a mesma do conftest.py

ERRO_LOGIN = "E-mail ou senha inválidos"


def entrar(anon_api, email, senha=SENHA_DE_TESTE):
    return anon_api.post("/auth/login", json={"email": email, "password": senha})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_correto_devolve_token_e_papel(anon_api, make_user):
    make_user(role="staff", email="balcao@cafe.test")
    r = entrar(anon_api, "balcao@cafe.test")
    assert r.status_code == 200
    corpo = r.json()
    assert set(corpo) == {"token", "token_type", "role", "expires_at"}
    assert corpo["token_type"] == "bearer"
    assert corpo["role"] == "staff"
    assert len(corpo["token"]) >= 40


def test_senha_errada_da_401_com_mensagem_generica(anon_api, make_user):
    make_user(email="balcao@cafe.test")
    r = entrar(anon_api, "balcao@cafe.test", "senha-errada-123")
    assert r.status_code == 401
    assert r.json()["detail"] == ERRO_LOGIN
    assert r.headers["www-authenticate"] == "Bearer"


def test_email_inexistente_da_a_mesma_resposta_da_senha_errada(anon_api):
    r = entrar(anon_api, "ninguem@cafe.test")
    assert r.status_code == 401
    assert r.json()["detail"] == ERRO_LOGIN


def test_conta_desativada_nao_entra_e_nao_revela_que_existe(anon_api, make_user):
    make_user(email="saiu@cafe.test", active=False)
    r = entrar(anon_api, "saiu@cafe.test")
    assert r.status_code == 401
    assert r.json()["detail"] == ERRO_LOGIN


def test_email_nao_diferencia_maiusculas(anon_api, make_user):
    make_user(email="ana@cafe.test")
    assert entrar(anon_api, "  ANA@Cafe.test ").status_code == 200


def test_senha_gigante_e_recusada_antes_do_hash(anon_api):
    r = anon_api.post("/auth/login", json={"email": "a@cafe.test", "password": "x" * 129})
    assert r.status_code == 422


def test_me_devolve_a_conta_sem_dados_secretos(anon_api, make_user):
    user_id = make_user(role="admin", email="dona@cafe.test")
    token = entrar(anon_api, "dona@cafe.test").json()["token"]
    r = anon_api.get("/auth/me", headers=bearer(token))
    assert r.status_code == 200
    assert r.json() == {"id": user_id, "email": "dona@cafe.test", "role": "admin"}


def test_sem_token_da_401_nao_autenticado(anon_api):
    r = anon_api.get("/auth/me")
    assert r.status_code == 401
    assert r.json()["detail"] == "Não autenticado"
    assert r.headers["www-authenticate"] == "Bearer"


def test_esquema_errado_no_header_da_401(anon_api):
    r = anon_api.get("/auth/me", headers={"Authorization": "Basic YWJjOmRlZg=="})
    assert r.status_code == 401
    assert r.json()["detail"] == "Não autenticado"


def test_token_inventado_da_401(anon_api):
    r = anon_api.get("/auth/me", headers=bearer("isto-nao-e-um-token-valido"))
    assert r.status_code == 401
    assert r.json()["detail"] == "Sessão inválida ou expirada"


def test_token_expirado_da_401(anon_api, make_user, conn):
    make_user(email="balcao@cafe.test")
    token = entrar(anon_api, "balcao@cafe.test").json()["token"]
    conn.execute(
        "UPDATE auth_session SET created_at = now() - interval '13 hours', "
        "expires_at = now() - interval '1 hour'"
    )
    r = anon_api.get("/auth/me", headers=bearer(token))
    assert r.status_code == 401
    assert r.json()["detail"] == "Sessão inválida ou expirada"


def test_sessao_dura_12_horas(anon_api, make_user, conn):
    make_user(email="balcao@cafe.test")
    entrar(anon_api, "balcao@cafe.test")
    duracao = conn.execute(
        "SELECT expires_at - created_at FROM auth_session"
    ).fetchone()[0]
    assert duracao.total_seconds() == 12 * 3600


def test_conta_desativada_depois_do_login_perde_acesso_na_hora(anon_api, make_user, conn):
    user_id = make_user(email="balcao@cafe.test")
    token = entrar(anon_api, "balcao@cafe.test").json()["token"]
    conn.execute("UPDATE app_user SET active = FALSE WHERE id = %s", (user_id,))
    r = anon_api.get("/auth/me", headers=bearer(token))
    assert r.status_code == 401
    assert r.json()["detail"] == "Sessão inválida ou expirada"


def test_logout_invalida_so_a_sessao_atual(anon_api, make_user):
    make_user(email="balcao@cafe.test")
    token_tablet = entrar(anon_api, "balcao@cafe.test").json()["token"]
    token_pc = entrar(anon_api, "balcao@cafe.test").json()["token"]
    assert token_tablet != token_pc

    r = anon_api.post("/auth/logout", headers=bearer(token_tablet))
    assert r.status_code == 204

    r = anon_api.get("/auth/me", headers=bearer(token_tablet))
    assert r.status_code == 401
    assert r.json()["detail"] == "Sessão inválida ou expirada"
    assert anon_api.get("/auth/me", headers=bearer(token_pc)).status_code == 200


def test_logout_sem_token_da_401(anon_api):
    r = anon_api.post("/auth/logout")
    assert r.status_code == 401
    assert r.json()["detail"] == "Não autenticado"


def test_base_guarda_so_hashes_nunca_token_nem_senha(anon_api, make_user, conn):
    user_id = make_user(email="balcao@cafe.test")
    token = entrar(anon_api, "balcao@cafe.test").json()["token"]

    guardado = conn.execute("SELECT token_hash FROM auth_session").fetchone()[0]
    assert guardado != token
    assert guardado == hashlib.sha256(token.encode()).hexdigest()

    senha_guardada = conn.execute(
        "SELECT password_hash FROM app_user WHERE id = %s", (user_id,)
    ).fetchone()[0]
    assert senha_guardada.startswith("$argon2id$")
    assert SENHA_DE_TESTE not in senha_guardada
