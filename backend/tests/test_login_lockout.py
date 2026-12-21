"""Bloqueio de login: 5 senhas erradas seguidas bloqueiam o e-mail por 10 minutos."""
from fastapi.testclient import TestClient

from app.db import get_connection
from app.main import app

SENHA = "senha-de-teste-123"
ERRADA = "senha-errada-123"
MSG_BLOQUEIO = "Demasiadas tentativas. Tente novamente mais tarde."


def entrar(cliente, email, senha=SENHA):
    return cliente.post("/auth/login", json={"email": email, "password": senha})


def errar(cliente, email, vezes):
    for _ in range(vezes):
        r = entrar(cliente, email, ERRADA)
        assert r.status_code == 401, r.text


def test_cinco_erros_seguidos_bloqueiam_ate_a_senha_certa(anon_api, make_user):
    make_user(email="ana@cafe.test")
    errar(anon_api, "ana@cafe.test", 5)  # as 5 falhas ainda respondem 401
    r = entrar(anon_api, "ana@cafe.test", SENHA)  # a certa já não entra
    assert r.status_code == 429
    assert r.json()["detail"] == MSG_BLOQUEIO
    espera = int(r.headers["retry-after"])
    assert 1 <= espera <= 600


def test_quatro_erros_nao_bloqueiam_e_o_acerto_zera_a_contagem(anon_api, make_user):
    make_user(email="ana@cafe.test")
    errar(anon_api, "ana@cafe.test", 4)
    assert entrar(anon_api, "ana@cafe.test").status_code == 200
    errar(anon_api, "ana@cafe.test", 4)  # recomeçou do zero: ainda não bloqueia
    assert entrar(anon_api, "ana@cafe.test").status_code == 200


def test_email_que_nao_existe_tambem_bloqueia_com_a_mesma_resposta(anon_api, make_user):
    make_user(email="existe@cafe.test")
    errar(anon_api, "existe@cafe.test", 5)
    errar(anon_api, "fantasma@cafe.test", 5)
    r1 = entrar(anon_api, "existe@cafe.test")
    r2 = entrar(anon_api, "fantasma@cafe.test")
    # Quem tenta adivinhar não consegue descobrir quais e-mails existem.
    assert r1.status_code == r2.status_code == 429
    assert r1.json() == r2.json() == {"detail": MSG_BLOQUEIO}


def test_maiusculas_e_espacos_contam_como_o_mesmo_email(anon_api, make_user):
    make_user(email="ana@cafe.test")
    for variante in ["ANA@cafe.test", " ana@cafe.test ", "Ana@Cafe.test", "ana@cafe.test", "ANA@CAFE.TEST"]:
        assert entrar(anon_api, variante, ERRADA).status_code == 401
    assert entrar(anon_api, "ana@cafe.test").status_code == 429


def test_bloquear_uma_conta_nao_afeta_as_outras(anon_api, make_user):
    make_user(email="ana@cafe.test")
    make_user(email="rui@cafe.test")
    errar(anon_api, "ana@cafe.test", 5)
    assert entrar(anon_api, "ana@cafe.test").status_code == 429
    assert entrar(anon_api, "rui@cafe.test").status_code == 200


def test_depois_do_bloqueio_expirar_a_senha_certa_entra_e_limpa_o_registo(anon_api, make_user, conn):
    make_user(email="ana@cafe.test")
    errar(anon_api, "ana@cafe.test", 5)
    conn.execute("UPDATE login_attempt SET locked_until = now() - interval '1 second'")
    assert entrar(anon_api, "ana@cafe.test").status_code == 200
    assert conn.execute("SELECT count(*) FROM login_attempt WHERE email = 'ana@cafe.test'").fetchone()[0] == 0


def test_depois_de_expirar_a_contagem_recomeca(anon_api, make_user, conn):
    make_user(email="ana@cafe.test")
    errar(anon_api, "ana@cafe.test", 5)
    conn.execute("UPDATE login_attempt SET locked_until = now() - interval '1 second'")
    errar(anon_api, "ana@cafe.test", 4)  # 1.ª a 4.ª do novo ciclo: não bloqueia
    assert entrar(anon_api, "ana@cafe.test").status_code == 200


def test_conta_desativada_tambem_conta_falhas(anon_api, make_user):
    make_user(email="saiu@cafe.test", active=False)
    errar(anon_api, "saiu@cafe.test", 5)
    assert entrar(anon_api, "saiu@cafe.test").status_code == 429


def test_login_apaga_registos_velhos_mas_guarda_os_bloqueios_ativos(anon_api, make_user, conn):
    make_user(email="ana@cafe.test")
    conn.execute(
        "INSERT INTO login_attempt (email, failures, last_failed_at) "
        "VALUES ('velho@cafe.test', 2, now() - interval '2 days')"
    )
    conn.execute(
        "INSERT INTO login_attempt (email, failures, locked_until, last_failed_at) "
        "VALUES ('bloqueado@cafe.test', 5, now() + interval '5 minutes', now() - interval '2 days')"
    )
    assert entrar(anon_api, "ana@cafe.test").status_code == 200
    restantes = {r[0] for r in conn.execute("SELECT email FROM login_attempt").fetchall()}
    assert "velho@cafe.test" not in restantes
    assert "bloqueado@cafe.test" in restantes


def test_login_apaga_sessoes_expiradas(anon_api, make_user, conn):
    user_id = make_user(email="ana@cafe.test")
    conn.execute(
        "INSERT INTO auth_session (user_id, token_hash, created_at, expires_at) "
        "VALUES (%s, 'sessao-velha', now() - interval '2 days', now() - interval '1 day')",
        (user_id,),
    )
    assert entrar(anon_api, "ana@cafe.test").status_code == 200
    assert conn.execute("SELECT count(*) FROM auth_session WHERE token_hash = 'sessao-velha'").fetchone()[0] == 0


# ------------------------------------------------------------------------------------
# Caminho REAL do get_db (sem a troca de conexão dos outros testes).
# Os testes acima usam uma conexão que nunca faz rollback, então não enxergam esta
# armadilha: se a rota LEVANTAR a exceção 401, o get_db desfaz o registo da falha e o
# bloqueio nunca acontece. Aqui cada pedido usa a sua própria conexão, como em produção.
# ------------------------------------------------------------------------------------
def test_bloqueio_funciona_no_caminho_real_do_get_db():
    email = "caminho-real-lockout@cafe.test"
    app.dependency_overrides.clear()
    cliente = TestClient(app)
    try:
        for _ in range(5):
            assert entrar(cliente, email, ERRADA).status_code == 401
        r = entrar(cliente, email, ERRADA)
        assert r.status_code == 429, "o registo das falhas foi desfeito pelo rollback do get_db"
    finally:
        limpeza = get_connection()
        limpeza.execute("DELETE FROM login_attempt WHERE email = %s", (email,))
        limpeza.commit()
        limpeza.close()
