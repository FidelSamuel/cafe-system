"""O ficheiro de Excel do mês e o que entrou por forma de pagamento."""
import re
import zipfile
from decimal import Decimal
from io import BytesIO

import pytest

from tests.test_finance import item, pedido_pago


def folhas(resposta) -> dict[str, dict[str, object]]:
    """Lê o .xlsx (que é um zip com XML) e devolve {folha: {"A1": valor}}."""
    assert resposta.status_code == 200, resposta.text
    with zipfile.ZipFile(BytesIO(resposta.content)) as z:
        partes = re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)
        textos = ["".join(re.findall(r"<t[^>]*>(.*?)</t>", p, re.S)) for p in partes]
        nomes = re.findall(r'<sheet name="([^"]+)"', z.read("xl/workbook.xml").decode())
        livro = {}
        for i, nome in enumerate(nomes, start=1):
            xml = z.read(f"xl/worksheets/sheet{i}.xml").decode()
            livro[nome] = {
                ref: textos[int(v)] if 't="s"' in resto else round(float(v), 2)
                for ref, resto, v in re.findall(
                    r'<c r="([A-Z]+\d+)"([^>]*)>(?:<f>[^<]*</f>)?<v>([^<]*)</v>', xml
                )
            }
        return livro


@pytest.fixture
def marco(api, conn):
    a, b = item(conn, "Bolo", "2.00"), item(conn, "Café", "0.85")
    pedido_pago(api, conn, [(a, 2), (b, 1)], "2026-03-10 12:00+00", metodo="cash")  # 4,85
    pedido_pago(api, conn, [(a, 1)], "2026-03-10 15:00+00", metodo="card")  # 2,00
    pedido_pago(api, conn, [(a, 5)], "2026-03-31 23:30+00")  # já é 1 de abril em Lisboa
    api.post("/expenses", json={"description": "Renda", "amount": "3.50", "category": "renda", "expense_date": "2026-03-01"})
    api.post("/expenses", json={"description": "Abril", "amount": "99", "expense_date": "2026-04-01"})


def test_pagamentos_por_dia_e_forma(api, marco):
    r = api.get("/finance/payments", params={"start": "2026-03-01", "end": "2026-03-31"})
    assert r.json() == [
        {"day": "2026-03-10", "method": "card", "orders": 1, "total": "2.00"},
        {"day": "2026-03-10", "method": "cash", "orders": 1, "total": "4.85"},
    ]


def test_pagamentos_somam_o_mesmo_que_o_resumo(api, marco):
    periodo = {"start": "2026-03-01", "end": "2026-04-30"}
    pagos = api.get("/finance/payments", params=periodo).json()
    resumo = api.get("/finance/summary", params=periodo).json()
    assert sum(Decimal(p["total"]) for p in pagos) == Decimal(resumo["revenue"])
    assert sum(p["orders"] for p in pagos) == resumo["orders"]


def test_pagamentos_com_periodo_ao_contrario_da_422(api):
    assert api.get("/finance/payments", params={"start": "2026-03-02", "end": "2026-03-01"}).status_code == 422


def test_ficheiro_do_mes(api, marco):
    r = api.get("/finance/report", params={"month": "2026-03"})
    livro = folhas(r)
    assert list(livro) == ["Resumo", "Vendas por dia", "O que se vendeu", "Despesas"]
    resumo = livro["Resumo"]
    assert resumo["A1"] == "Contas de março de 2026"
    assert (resumo["B4"], resumo["B5"], resumo["B6"]) == (6.85, 3.5, 3.35)
    assert (resumo["B9"], resumo["B10"], resumo["B11"]) == (4.85, 2, 0)
    assert resumo["B15"] == 3.5  # renda
    vendas = livro["Vendas por dia"]
    assert "A35" in vendas and vendas["A36"] == "Total do mês"  # 31 dias, mesmo os sem vendas
    assert (vendas["C14"], vendas["G14"], vendas["C36"], vendas["G36"]) == (2, 6.85, 2, 6.85)
    itens = livro["O que se vendeu"]
    assert [itens[c] for c in ("A5", "B5", "C5", "A6", "C6", "C7")] == ["Bolo", 3, 6, "Café", 0.85, 6.85]
    assert "Abril" not in livro["Despesas"].values()
    assert "no-store" in r.headers["cache-control"]
    assert 'filename="Contas-2026-03.xlsx"' in r.headers["content-disposition"]


def test_texto_com_igual_nao_vira_formula(api):
    """=HYPERLINK(...) escrito numa despesa não pode correr no Excel de quem abre."""
    perigo = "=HYPERLINK(1)"
    api.post("/expenses", json={"description": perigo, "note": perigo, "amount": "1", "expense_date": "2026-03-01"})
    r = api.get("/finance/report", params={"month": "2026-03"})
    assert folhas(r)["Despesas"]["B5"] == perigo
    with zipfile.ZipFile(BytesIO(r.content)) as z:
        assert "HYPERLINK" not in z.read("xl/worksheets/sheet4.xml").decode()


def test_mes_vazio_abre_na_mesma(api):
    livro = folhas(api.get("/finance/report", params={"month": "2026-02"}))
    assert livro["Resumo"]["B6"] == 0
    assert livro["Vendas por dia"]["A33"] == "Total do mês"


def test_o_mes_atual_para_em_hoje(api, conn):
    hoje = conn.execute("SELECT (now() AT TIME ZONE 'Europe/Lisbon')::date").fetchone()[0]
    livro = folhas(api.get("/finance/report", params={"month": f"{hoje:%Y-%m}"}))
    assert livro["Vendas por dia"][f"A{5 + hoje.day}"] == "Total do mês"


@pytest.mark.parametrize("mes", ["2026-13", "2026-3", "março", "2099-01"])
def test_mes_invalido_ou_futuro_da_422(api, mes):
    assert api.get("/finance/report", params={"month": mes}).status_code == 422


def test_margem_avisa_ingrediente_sem_preco(api, conn):
    from tests.test_finance import ingrediente
    item(conn, "Com preço", "2", "batch", [(ingrediente(conn, "F", "0.001"), 10)])
    item(conn, "Sem preço", "2", "batch", [(ingrediente(conn, "S"), 10)])
    assert {m["name_pt"]: m["missing_cost"] for m in api.get("/finance/margins").json()} == {
        "Com preço": False, "Sem preço": True,
    }
