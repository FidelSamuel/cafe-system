"""Troca de senha (própria conta) e redefinição pelo administrador."""
from fastapi.testclient import TestClient

from app.db import get_connection
from app.main import app
from app.security import hash_password

SENHA = "senha-de-teste-123"
NOVA = "outra-senha-bem-longa"


def entrar(cliente, email, senha=SENHA):
    return cliente.post("/auth/login", json={"email": email, "password": senha})


def bearer(resposta):
    return {"Authorization": f"Bearer {resposta.json()['token']}"}


def trocar(cliente, headers, atual=SENHA, nova=NOVA):
    return cliente.post(
        "/auth/change-password",
        json={"current_password": atual, "new_password": nova},
        headers=headers,
    )


# ---------------------------------------------------------------- própria conta
def test_troca_de_senha_funciona(anon_api, make_user):
    make_user(email="ana@cafe.test")
    headers = bearer(entrar(anon_api, "ana@cafe.test"))
    assert trocar(anon_api, headers).status_code == 204
    assert entrar(anon_api, "ana@cafe.test", SENHA).status_code == 401
    assert entrar(anon_api, "ana@cafe.test", NOVA).status_code == 200


def test_senha_atual_errada_da_403_e_nada_muda(anon_api, make_user):
    make_user(email="ana@cafe.test")
    headers = bearer(entrar(anon_api, "ana@cafe.test"))
    r = trocar(anon_api, headers, atual="senha-errada-123")
    assert r.status_code == 403
    assert r.json()["detail"] == "Senha atual incorreta"
    assert entrar(anon_api, "ana@cafe.test", SENHA).status_code == 200


def test_nova_senha_curta_ou_gigante_da_422(anon_api, make_user):
    make_user(email="ana@cafe.test")
    headers = bearer(entrar(anon_api, "ana@cafe.test"))
    assert trocar(anon_api, headers, nova="curta").status_code == 422
    assert trocar(anon_api, headers, nova="x" * 129).status_code == 422


def test_nova_senha_igual_a_atual_da_409(anon_api, make_user):
    make_user(email="ana@cafe.test")
    headers = bearer(entrar(anon_api, "ana@cafe.test"))
    r = trocar(anon_api, headers, nova=SENHA)
    assert r.status_code == 409
    assert r.json()["detail"] == "A nova senha tem de ser diferente da atual"


def test_trocar_derruba_as_outras_sessoes_e_mantem_a_atual(anon_api, make_user):
    make_user(email="ana@cafe.test")
    sessao_tablet = bearer(entrar(anon_api, "ana@cafe.test"))
    sessao_pc = bearer(entrar(anon_api, "ana@cafe.test"))
    assert trocar(anon_api, sessao_pc).status_code == 204
    assert anon_api.get("/auth/me", headers=sessao_pc).status_code == 200
    r = anon_api.get("/auth/me", headers=sessao_tablet)
    assert r.status_code == 401
    assert r.json()["detail"] == "Sessão inválida ou expirada"


def test_so_a_conta_de_quem_pediu_muda(anon_api, make_user):
    make_user(email="ana@cafe.test")
    make_user(email="rui@cafe.test")
    headers = bearer(entrar(anon_api, "ana@cafe.test"))
    trocar(anon_api, headers)
    assert entrar(anon_api, "rui@cafe.test", SENHA).status_code == 200


def test_adivinhar_a_senha_atual_tambem_bloqueia(anon_api, make_user):
    make_user(email="ana@cafe.test")
    headers = bearer(entrar(anon_api, "ana@cafe.test"))
    for _ in range(5):
        assert trocar(anon_api, headers, atual="senha-errada-123").status_code == 403
    r = trocar(anon_api, headers)  # nem a senha certa passa enquanto bloqueado
    assert r.status_code == 429
    assert "retry-after" in r.headers
    assert entrar(anon_api, "ana@cafe.test").status_code == 429  # o login fica bloqueado também


def test_troca_correta_limpa_as_falhas_acumuladas(anon_api, make_user, conn):
    make_user(email="ana@cafe.test")
    headers = bearer(entrar(anon_api, "ana@cafe.test"))
    for _ in range(3):
        trocar(anon_api, headers, atual="senha-errada-123")
    assert trocar(anon_api, headers).status_code == 204
    assert conn.execute("SELECT count(*) FROM login_attempt WHERE email = 'ana@cafe.test'").fetchone()[0] == 0


# ---------------------------------------------------------------- admin redefine
def test_admin_redefine_a_senha_de_um_funcionario(anon_api, login_as, make_user, conn):
    admin = login_as("admin")
    staff_id = make_user(email="balcao@cafe.test")
    sessao = bearer(entrar(anon_api, "balcao@cafe.test"))
    # a conta do balcão tinha ficado bloqueada
    conn.execute("INSERT INTO login_attempt (email, failures, locked_until) VALUES ('balcao@cafe.test', 5, now() + interval '9 minutes')")

    r = anon_api.post(f"/users/{staff_id}/reset-password", json={"new_password": NOVA}, headers=admin)
    assert r.status_code == 204

    assert anon_api.get("/auth/me", headers=sessao).status_code == 401  # sessões antigas caem
    assert entrar(anon_api, "balcao@cafe.test", SENHA).status_code == 401
    assert entrar(anon_api, "balcao@cafe.test", NOVA).status_code == 200  # e o bloqueio acabou


def test_admin_nao_redefine_a_propria_senha_por_aqui(anon_api, login_as):
    admin = login_as("admin")
    meu_id = anon_api.get("/auth/me", headers=admin).json()["id"]
    r = anon_api.post(f"/users/{meu_id}/reset-password", json={"new_password": NOVA}, headers=admin)
    assert r.status_code == 409
    assert r.json()["detail"] == "Use a troca de senha da própria conta"


def test_redefinir_conta_inexistente_da_404(anon_api, login_as):
    r = anon_api.post("/users/999999/reset-password", json={"new_password": NOVA}, headers=login_as("admin"))
    assert r.status_code == 404
    assert r.json()["detail"] == "Conta não encontrada"


def test_redefinir_com_senha_curta_da_422(anon_api, login_as, make_user):
    staff_id = make_user(email="balcao@cafe.test")
    r = anon_api.post(f"/users/{staff_id}/reset-password", json={"new_password": "curta"}, headers=login_as("admin"))
    assert r.status_code == 422


def test_staff_nao_redefine_senhas_e_nada_muda(anon_api, login_as, make_user):
    alvo = make_user(email="alvo@cafe.test")
    r = anon_api.post(f"/users/{alvo}/reset-password", json={"new_password": NOVA}, headers=login_as("staff"))
    assert r.status_code == 403
    assert entrar(anon_api, "alvo@cafe.test", SENHA).status_code == 200


# ------------------------------------------------------------------------------------
# Caminho REAL do get_db: a falha na senha atual tem de ficar gravada (ver test_login_lockout).
# ------------------------------------------------------------------------------------
def test_bloqueio_da_troca_de_senha_funciona_no_caminho_real_do_get_db():
    email = "caminho-real-troca@cafe.test"
    preparo = get_connection()
    preparo.execute(
        "INSERT INTO app_user (email, password_hash, role) VALUES (%s, %s, 'staff')",
        (email, hash_password(SENHA)),
    )
    preparo.commit()
    preparo.close()
    app.dependency_overrides.clear()
    cliente = TestClient(app)
    try:
        headers = bearer(entrar(cliente, email))
        for _ in range(5):
            assert trocar(cliente, headers, atual="senha-errada-123").status_code == 403
        r = trocar(cliente, headers)
        assert r.status_code == 429, "o registo das falhas foi desfeito pelo rollback do get_db"
    finally:
        limpeza = get_connection()
        limpeza.execute("DELETE FROM app_user WHERE email = %s", (email,))  # sessões saem em cascata
        limpeza.execute("DELETE FROM login_attempt WHERE email = %s", (email,))
        limpeza.commit()
        limpeza.close()
