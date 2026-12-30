"""Matriz de acesso: TODA rota da API precisa estar classificada aqui.

Se alguém criar uma rota nova e esquecer de a classificar, o primeiro teste
falha. É a rede de segurança contra "esqueci de proteger a rota".

public = qualquer pessoa | auth = qualquer conta | staff = staff ou admin | admin = só admin
device = só o tablet de uma mesa (cabeçalho X-Device-Token)
"""
import re

import pytest

from app.main import app

ACESSO = {
    ("GET", "/"): "public",
    ("GET", "/health"): "public",
    ("GET", "/health/db"): "public",
    ("GET", "/public/menu"): "public",
    ("GET", "/allergens"): "public",
    ("POST", "/auth/login"): "public",
    ("GET", "/public/events"): "public",
    ("POST", "/auth/logout"): "auth",
    ("GET", "/auth/me"): "auth",
    ("POST", "/auth/change-password"): "auth",
    # balcão
    ("POST", "/orders"): "staff",  # o balcão lança pedidos com o número da mesa
    ("GET", "/orders"): "staff",
    ("GET", "/orders/{order_id}"): "staff",
    ("PATCH", "/orders/{order_id}/status"): "staff",
    ("POST", "/orders/{order_id}/pay"): "staff",
    ("POST", "/orders/{order_id}/cancel"): "staff",  # depois do preparo: só admin
    ("GET", "/tables"): "staff",
    ("POST", "/tables/{number}/calls"): "staff",
    ("GET", "/calls"): "staff",
    ("POST", "/calls/{call_id}/attend"): "staff",
    ("POST", "/tables/{number}/pay"): "staff",  # a mesa inteira, tudo ou nada
    ("GET", "/availability"): "staff",
    ("PATCH", "/availability/{menu_item_id}"): "staff",
    # administração
    ("GET", "/ingredients"): "admin",
    ("POST", "/ingredients"): "admin",
    ("GET", "/ingredients/{ingredient_id}"): "admin",
    ("PUT", "/ingredients/{ingredient_id}"): "admin",
    ("POST", "/ingredients/{ingredient_id}/entries"): "admin",
    ("POST", "/ingredients/{ingredient_id}/count"): "admin",
    ("POST", "/menu-items/{menu_item_id}/count"): "staff",  # quem está ao balcão é que os vê
    ("GET", "/stock/history"): "admin",
    ("GET", "/menu-items"): "admin",
    ("POST", "/menu-items"): "admin",
    ("GET", "/menu-items/{menu_item_id}"): "admin",
    ("PUT", "/menu-items/{menu_item_id}"): "admin",
    ("PATCH", "/menu-items/{menu_item_id}/price"): "admin",
    ("POST", "/menu-items/{menu_item_id}/archive"): "admin",
    ("POST", "/menu-items/{menu_item_id}/restore"): "admin",
    ("POST", "/photos"): "admin",
    ("GET", "/photos/{photo_id}.webp"): "public",
    ("PUT", "/menu-items/{menu_item_id}/recipe"): "admin",
    ("PUT", "/menu-items/{menu_item_id}/allergens"): "admin",
    ("POST", "/menu-items/{menu_item_id}/production"): "staff",  # quem faz os doces regista-os
    ("GET", "/production"): "staff",
    ("POST", "/tables"): "admin",
    ("GET", "/users"): "admin",
    ("POST", "/users"): "admin",
    ("PUT", "/users/{user_id}"): "admin",
    ("POST", "/users/{user_id}/activate"): "admin",
    ("GET", "/tables/devices"): "admin",
    ("PUT", "/tables/{number}/active"): "admin",
    ("GET", "/events"): "admin",
    ("POST", "/events"): "admin",
    ("PUT", "/events/{event_id}"): "admin",
    ("DELETE", "/events/{event_id}"): "admin",
    ("POST", "/tables/{number}/device-token"): "admin",
    ("DELETE", "/tables/{number}/device-token"): "admin",
    # tablet da mesa
    ("POST", "/device/orders"): "device",
    ("GET", "/device/orders"): "device",
    ("GET", "/device/bill"): "device",
    ("POST", "/device/calls"): "device",
    ("GET", "/device/calls"): "device",
    ("POST", "/users/{user_id}/deactivate"): "admin",
    ("POST", "/users/{user_id}/reset-password"): "admin",
    # finanças (decisão do dono: só o administrador)
    ("POST", "/expenses"): "admin",
    ("GET", "/expenses"): "admin",
    ("GET", "/expenses/{expense_id}"): "admin",
    ("PUT", "/expenses/{expense_id}"): "admin",
    ("DELETE", "/expenses/{expense_id}"): "admin",
    ("GET", "/finance/daily-revenue"): "admin",
    ("GET", "/finance/margins"): "admin",
    ("GET", "/finance/payments"): "admin",
    ("GET", "/finance/report"): "admin",
    ("GET", "/finance/summary"): "admin",
    # categorias do cardápio
    ("GET", "/translations"): "admin",
    ("POST", "/translations"): "admin",
    ("POST", "/categories"): "admin",
    ("GET", "/categories"): "admin",
    ("PUT", "/categories/{category_id}"): "admin",
    ("PUT", "/categories/order"): "admin",
    ("DELETE", "/categories/{category_id}"): "admin",
    ("PUT", "/menu-items/{menu_item_id}/category"): "admin",
}


def rotas_da_api():
    """Lê as rotas do próprio app (pelo esquema OpenAPI, igual ao /docs)."""
    rotas = set()
    for caminho, metodos in app.openapi()["paths"].items():
        for metodo in metodos:
            rotas.add((metodo.upper(), caminho))
    return rotas


def chamar(cliente, metodo, caminho, headers=None):
    url = re.sub(r"\{[^}]+\}", "999999", caminho)
    if metodo == "GET":
        return cliente.get(url, headers=headers)
    if metodo == "DELETE":
        return cliente.delete(url, headers=headers)
    return cliente.request(metodo, url, json={}, headers=headers)


def rotas(*niveis):
    return sorted(r for r, nivel in ACESSO.items() if nivel in niveis)


def test_toda_rota_esta_classificada():
    existentes = rotas_da_api()
    sem_classificacao = existentes - set(ACESSO)
    classificadas_mas_inexistentes = set(ACESSO) - existentes
    assert sem_classificacao == set(), f"Rotas novas sem nível de acesso: {sem_classificacao}"
    assert classificadas_mas_inexistentes == set(), (
        f"Rotas na matriz que já não existem: {classificadas_mas_inexistentes}"
    )


@pytest.mark.parametrize("metodo,caminho", rotas("public"))
def test_rotas_publicas_abrem_sem_login(anon_api, metodo, caminho):
    r = chamar(anon_api, metodo, caminho)
    assert r.status_code not in (401, 403), r.text


@pytest.mark.parametrize("metodo,caminho", rotas("auth", "staff", "admin"))
def test_sem_login_da_401(anon_api, metodo, caminho):
    r = chamar(anon_api, metodo, caminho)
    assert r.status_code == 401
    assert r.json()["detail"] == "Não autenticado"


@pytest.mark.parametrize("metodo,caminho", rotas("auth", "staff", "admin"))
def test_token_invalido_da_401(anon_api, metodo, caminho):
    r = chamar(anon_api, metodo, caminho, headers={"Authorization": "Bearer inventado"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Sessão inválida ou expirada"


@pytest.mark.parametrize("metodo,caminho", rotas("admin"))
def test_staff_nas_rotas_de_admin_da_403(anon_api, login_as, metodo, caminho):
    r = chamar(anon_api, metodo, caminho, headers=login_as("staff"))
    assert r.status_code == 403
    assert r.json()["detail"] == "Sem permissão para esta ação"


@pytest.mark.parametrize("metodo,caminho", rotas("auth", "staff"))
def test_staff_passa_nas_rotas_do_balcao(anon_api, login_as, metodo, caminho):
    r = chamar(anon_api, metodo, caminho, headers=login_as("staff"))
    assert r.status_code not in (401, 403), r.text


@pytest.mark.parametrize("metodo,caminho", rotas("auth", "staff", "admin"))
def test_admin_passa_em_todas_as_rotas(anon_api, login_as, metodo, caminho):
    r = chamar(anon_api, metodo, caminho, headers=login_as("admin"))
    assert r.status_code not in (401, 403), r.text


# ------------------------------ tablet da mesa ------------------------------

@pytest.mark.parametrize("metodo,caminho", rotas("device"))
def test_tablet_sem_token_da_401(anon_api, metodo, caminho):
    r = chamar(anon_api, metodo, caminho)
    assert r.status_code == 401
    assert r.json()["detail"] == "Token de mesa ausente"


@pytest.mark.parametrize("metodo,caminho", rotas("device"))
def test_tablet_com_token_inventado_da_401(anon_api, metodo, caminho):
    r = chamar(anon_api, metodo, caminho, headers={"X-Device-Token": "inventado"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Token de mesa inválido"


@pytest.mark.parametrize("papel", ["staff", "admin"])
@pytest.mark.parametrize("metodo,caminho", rotas("device"))
def test_login_de_funcionario_nao_abre_rotas_do_tablet(anon_api, login_as, metodo, caminho, papel):
    r = chamar(anon_api, metodo, caminho, headers=login_as(papel))
    assert r.status_code == 401
    assert r.json()["detail"] == "Token de mesa ausente"


@pytest.mark.parametrize("metodo,caminho", rotas("device"))
def test_token_valido_passa_nas_rotas_do_tablet(anon_api, make_device, metodo, caminho):
    _, headers = make_device()
    r = chamar(anon_api, metodo, caminho, headers=headers)
    assert r.status_code not in (401, 403), r.text


@pytest.mark.parametrize("metodo,caminho", rotas("auth", "staff", "admin"))
def test_token_de_mesa_nao_abre_nenhuma_rota_de_funcionario(anon_api, make_device, metodo, caminho):
    _, headers = make_device()
    r = chamar(anon_api, metodo, caminho, headers=headers)
    assert r.status_code == 401
    assert r.json()["detail"] == "Não autenticado"
