"""O ficheiro de Excel com as contas de um mês, para guardar ou dar ao contabilista."""
from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from typing import Annotated

import xlsxwriter
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from xlsxwriter.utility import xl_rowcol_to_cell

from app.auth import require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])

MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
    "agosto", "setembro", "outubro", "novembro", "dezembro",
)
DIAS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
FORMAS = {"cash": "Dinheiro", "card": "Multibanco", "mbway": "MB WAY"}
TIPOS = {
    "compras": "Compras",
    "renda": "Renda",
    "pessoal": "Ordenados",
    "servicos": "Contas (luz, água…)",
    "outro": "Outras",
}

CHOCOLATE, DOURADO, SUAVE, LINHA, CREME = (
    "#3A2216", "#B07A1E", "#6B5646", "#ECE7E0", "#FBF7F1",
)
EUROS = '#,##0.00 "€"'

COMO_LER = (
    ("Vendas", "Pedidos já pagos, no dia em que foram pagos (hora de Portugal). "
     "Os cancelados e os que estão por pagar não entram."),
    ("Despesas", "O que foi registado no painel, no dia da despesa. "
     "As compras de ingredientes entram aqui quando se regista a compra no Stock."),
    ("Resultado", "Vendas menos despesas. Não é o lucro: os preços incluem o IVA, "
     "e faltam os impostos e tudo o que não foi registado."),
    ("Para que serve", "Para acompanhar o café e ajudar o contabilista. "
     "Não substitui as faturas nem é um documento fiscal."),
)


class _Folhas:
    """O livro de Excel e os estilos que as folhas partilham."""

    def __init__(self, destino: BytesIO):
        # Um texto começado por "=" é só texto. Sem isto, o Excel corria-o como fórmula.
        self.livro = xlsxwriter.Workbook(
            destino,
            {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False},
        )
        self._estilos = {}

    def estilo(self, **opcoes):
        chave = tuple(sorted(opcoes.items()))
        if chave not in self._estilos:
            base = {"font_name": "Calibri", "font_size": 11, "valign": "vcenter"}
            self._estilos[chave] = self.livro.add_format(base | opcoes)
        return self._estilos[chave]

    def celula(self, **opcoes):
        return self.estilo(bottom=1, bottom_color=LINHA, **opcoes)

    def total(self, **opcoes):
        return self.estilo(bold=True, top=2, top_color=CHOCOLATE, bg_color=CREME, **opcoes)

    def nova(self, nome: str, titulo: str, explicacao: str, larguras: list[int]):
        folha = self.livro.add_worksheet(nome)
        folha.hide_gridlines(2)
        folha.set_default_row(19)
        for coluna, largura in enumerate(larguras):
            folha.set_column(coluna, coluna, largura)
        ultima = len(larguras) - 1
        folha.set_row(0, 34)
        folha.set_row(1, 34)
        folha.write_string(0, 0, titulo, self.estilo(bold=True, font_size=20, font_color=CHOCOLATE))
        folha.merge_range(
            1, 0, 1, ultima, explicacao, self.estilo(font_color=SUAVE, text_wrap=True)
        )
        folha.set_paper(9)  # A4
        folha.fit_to_pages(1, 0)
        folha.set_margins(left=0.5, right=0.5)
        folha.center_horizontally()
        folha.set_footer("&LCantinho Gourmet da Silvana&RPágina &P de &N")
        return folha

    def cabecalho(self, folha, linha: int, nomes: list[str], numeros_desde: int):
        folha.set_row(linha, 22)
        for coluna, nome in enumerate(nomes):
            folha.write_string(
                linha, coluna, nome,
                self.estilo(
                    bold=True, font_color="white", bg_color=CHOCOLATE,
                    align="right" if coluna >= numeros_desde else "left",
                ),
            )


def _somar(folha, linha, coluna, desde, ate, valor, estilo):
    """Uma soma verdadeira do Excel, já com o resultado (para quem abre no telemóvel)."""
    if ate < desde:
        folha.write_number(linha, coluna, 0, estilo)
        return
    primeira, ultima = xl_rowcol_to_cell(desde, coluna), xl_rowcol_to_cell(ate, coluna)
    folha.write_formula(linha, coluna, f"=SUM({primeira}:{ultima})", estilo, float(valor))


def _folha_vendas(folhas: _Folhas, dias: list[date], vendas, pedidos):
    folha = folhas.nova(
        "Vendas por dia", "Vendas por dia",
        "Quanto entrou em cada dia e como os clientes pagaram.",
        [13, 11, 10, 14, 14, 14, 15],
    )
    folhas.cabecalho(folha, 3, ["Dia", "", "Pedidos", *FORMAS.values(), "Total"], 2)
    folha.freeze_panes(4, 0)
    folha.repeat_rows(3)
    primeira = 4
    dinheiro = folhas.celula(num_format=EUROS)
    for i, dia in enumerate(dias):
        linha = primeira + i
        folha.write_datetime(linha, 0, dia, folhas.celula(num_format="dd/mm/yyyy", align="left"))
        folha.write_string(linha, 1, DIAS[dia.weekday()], folhas.celula(font_color=SUAVE))
        folha.write_number(linha, 2, len(pedidos[dia]), folhas.celula())
        for coluna, forma in enumerate(FORMAS, start=3):
            folha.write_number(linha, coluna, float(vendas[dia, forma]), dinheiro)
        folha.write_formula(
            linha, 6, f"=SUM(D{linha + 1}:F{linha + 1})",
            folhas.celula(num_format=EUROS, bold=True),
            float(sum(vendas[dia, forma] for forma in FORMAS)),
        )
    fim = primeira + len(dias)
    folha.write_string(fim, 0, "Total do mês", folhas.total())
    folha.write_blank(fim, 1, None, folhas.total())
    _somar(folha, fim, 2, primeira, fim - 1, sum(len(p) for p in pedidos.values()), folhas.total())
    por_forma = [sum(vendas[d, f] for d in dias) for f in FORMAS]
    for coluna, valor in enumerate([*por_forma, sum(por_forma)], start=3):
        _somar(folha, fim, coluna, primeira, fim - 1, valor, folhas.total(num_format=EUROS))
    return fim


def _folha_itens(folhas: _Folhas, itens):
    folha = folhas.nova(
        "O que se vendeu", "O que se vendeu",
        "Cada item do menu, do que rendeu mais para o que rendeu menos.",
        [40, 14, 16],
    )
    folhas.cabecalho(folha, 3, ["Item", "Quantidade", "Total"], 1)
    folha.freeze_panes(4, 0)
    folha.repeat_rows(3)
    ordenados = sorted(itens.items(), key=lambda par: (-par[1][1], par[0]))
    for linha, (nome, (quantidade, total)) in enumerate(ordenados, start=4):
        folha.write_string(linha, 0, nome, folhas.celula())
        folha.write_number(linha, 1, quantidade, folhas.celula())
        folha.write_number(linha, 2, float(total), folhas.celula(num_format=EUROS))
    fim = 4 + len(ordenados)
    folha.write_string(fim, 0, "Total do mês", folhas.total())
    _somar(folha, fim, 1, 4, fim - 1, sum(q for q, _ in itens.values()), folhas.total())
    _somar(folha, fim, 2, 4, fim - 1, sum(t for _, t in itens.values()),
           folhas.total(num_format=EUROS))


def _folha_despesas(folhas: _Folhas, despesas):
    folha = folhas.nova(
        "Despesas", "Despesas",
        "Tudo o que foi registado neste mês, da primeira para a última.",
        [13, 38, 21, 14, 38],
    )
    folhas.cabecalho(folha, 3, ["Dia", "O que foi", "Tipo", "Valor", "Nota"], 99)
    folha.write_string(3, 3, "Valor", folhas.estilo(
        bold=True, font_color="white", bg_color=CHOCOLATE, align="right"))
    folha.write_string(3, 4, "Nota", folhas.estilo(
        bold=True, font_color="white", bg_color=CHOCOLATE, indent=1))
    folha.freeze_panes(4, 0)
    folha.repeat_rows(3)
    folha.set_landscape()
    for linha, (dia, descricao, tipo, valor, nota) in enumerate(despesas, start=4):
        folha.write_datetime(linha, 0, dia, folhas.celula(num_format="dd/mm/yyyy", align="left"))
        folha.write_string(linha, 1, descricao, folhas.celula(text_wrap=True))
        folha.write_string(linha, 2, TIPOS[tipo], folhas.celula(font_color=SUAVE))
        folha.write_number(linha, 3, float(valor), folhas.celula(num_format=EUROS))
        folha.write_string(linha, 4, nota or "", folhas.celula(text_wrap=True, font_color=SUAVE, indent=1))
    fim = 4 + len(despesas)
    folha.write_string(fim, 0, "Total do mês", folhas.total())
    for coluna in (1, 2, 4):
        folha.write_blank(fim, coluna, None, folhas.total())
    _somar(folha, fim, 3, 4, fim - 1, sum(d[3] for d in despesas), folhas.total(num_format=EUROS))
    return fim


def _preencher_resumo(folhas, folha, dias, vendas, despesas, fim_vendas, fim_despesas):
    dinheiro = folhas.celula(num_format=EUROS)
    total_vendas = sum(vendas.values(), Decimal(0))
    total_despesas = sum((d[3] for d in despesas), Decimal(0))
    seccao = folhas.estilo(bold=True, font_size=13, font_color=CHOCOLATE)

    grande = {"bold": True, "font_size": 14}
    linhas = (
        ("Vendas", f"='Vendas por dia'!G{fim_vendas + 1}", total_vendas),
        ("Despesas", f"=Despesas!D{fim_despesas + 1}", total_despesas),
    )
    for linha, (nome, formula, valor) in enumerate(linhas, start=3):
        folha.set_row(linha, 24)
        folha.write_string(linha, 0, nome, folhas.celula(font_size=14))
        folha.write_formula(linha, 1, formula, folhas.celula(num_format=EUROS, **grande), float(valor))
    folha.set_row(5, 30)
    destaque = {"bold": True, "font_size": 16, "font_color": "white", "bg_color": CHOCOLATE}
    folha.write_string(5, 0, "Resultado (vendas menos despesas)", folhas.estilo(**destaque))
    folha.write_formula(
        5, 1, "=B4-B5", folhas.estilo(num_format=EUROS, **destaque),
        float(total_vendas - total_despesas),
    )

    folha.write_string(7, 0, "Como os clientes pagaram", seccao)
    for i, (forma, nome) in enumerate(FORMAS.items()):
        coluna = "DEF"[i]
        folha.write_string(8 + i, 0, nome, folhas.celula())
        folha.write_formula(
            8 + i, 1, f"='Vendas por dia'!{coluna}{fim_vendas + 1}", dinheiro,
            float(sum(vendas[d, forma] for d in dias)),
        )

    folha.write_string(12, 0, "Para onde foi o dinheiro", seccao)
    for i, (tipo, nome) in enumerate(TIPOS.items()):
        valor = sum((d[3] for d in despesas if d[2] == tipo), Decimal(0))
        folha.write_string(13 + i, 0, nome, folhas.celula())
        folha.write_formula(
            13 + i, 1,
            f"=SUMIF(Despesas!C5:C{fim_despesas + 1},A{14 + i},Despesas!D5:D{fim_despesas + 1})",
            dinheiro, float(valor),
        )

    grafico = folhas.livro.add_chart({"type": "column"})
    grafico.add_series({
        "name": "Vendas",
        "categories": ["Vendas por dia", 4, 0, fim_vendas - 1, 0],
        "values": ["Vendas por dia", 4, 6, fim_vendas - 1, 6],
        "fill": {"color": DOURADO},
        "gap": 40,
    })
    grafico.set_title({
        "name": "Vendas de cada dia (€)", "overlay": False,
        "name_font": {"size": 12, "color": CHOCOLATE},
    })
    grafico.set_legend({"none": True})
    fonte = {"color": SUAVE, "size": 9}
    grafico.set_x_axis({
        "num_format": "d", "text_axis": True, "num_font": fonte, "line": {"color": LINHA},
    })
    grafico.set_y_axis({
        "num_format": "#,##0", "num_font": fonte, "min": 0,
        "line": {"none": True}, "major_gridlines": {"visible": True, "line": {"color": LINHA}},
    })
    grafico.set_chartarea({"border": {"color": LINHA}})
    grafico.set_size({"width": 566, "height": 300})
    folha.insert_chart(19, 0, grafico, {"description": "Vendas de cada dia do mês, em euros"})

    folha.write_string(33, 0, "Como ler este ficheiro", seccao)
    explicar = folhas.celula(text_wrap=True, valign="top")
    for linha, (nome, texto) in enumerate(COMO_LER, start=34):
        folha.set_row(linha, 36)
        folha.merge_range(linha, 0, linha, 1, "", explicar)
        folha.write_rich_string(
            linha, 0, folhas.estilo(bold=True, font_color=CHOCOLATE), f"{nome}. ",
            folhas.estilo(), texto, explicar,
        )
    folha.fit_to_pages(1, 1)


def montar_relatorio(ano: int, mes: int, hoje: date, linhas, despesas) -> bytes:
    """linhas: (pedido, dia, forma, item, quantidade, preço) de cada item vendido."""
    ultimo = date(ano, mes, monthrange(ano, mes)[1])
    fim = min(ultimo, hoje)
    dias = [date(ano, mes, 1) + timedelta(days=i) for i in range(fim.day)]

    vendas = defaultdict(Decimal)
    pedidos = defaultdict(set)
    itens = defaultdict(lambda: (0, Decimal(0)))
    for pedido, dia, forma, nome, quantidade, preco in linhas:
        vendas[dia, forma] += quantidade * preco
        pedidos[dia].add(pedido)
        antes = itens[nome]
        itens[nome] = (antes[0] + quantidade, antes[1] + quantidade * preco)

    destino = BytesIO()
    folhas = _Folhas(destino)
    folhas.livro.set_properties({
        "title": f"Contas de {MESES[mes - 1]} de {ano}",
        "author": "Cantinho Gourmet da Silvana",
    })
    explicacao = "Cantinho Gourmet da Silvana."
    if fim < ultimo:
        explicacao += f" O mês ainda não acabou: vai até ao dia {fim.day}."
    # É a primeira folha, mas só se preenche no fim: soma o que está nas outras.
    resumo = folhas.nova("Resumo", f"Contas de {MESES[mes - 1]} de {ano}", explicacao, [58, 22])
    fim_vendas = _folha_vendas(folhas, dias, vendas, pedidos)
    _folha_itens(folhas, itens)
    fim_despesas = _folha_despesas(folhas, despesas)
    _preencher_resumo(folhas, resumo, dias, vendas, despesas, fim_vendas, fim_despesas)
    folhas.livro.close()
    return destino.getvalue()


@router.get("/finance/report")
def monthly_report(
    month: Annotated[str, Query(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$")], conn: DbConn
):
    ano, mes = int(month[:4]), int(month[5:])
    hoje = conn.execute("SELECT (now() AT TIME ZONE 'Europe/Lisbon')::date").fetchone()[0]
    inicio = date(ano, mes, 1)
    if inicio > hoje:
        raise HTTPException(status_code=422, detail="Esse mês ainda não começou")
    # Uma só leitura: assim as folhas batem certo mesmo que paguem uma conta a meio.
    linhas = conn.execute(
        "SELECT o.id, (o.paid_at AT TIME ZONE 'Europe/Lisbon')::date, o.payment_method, "
        "       i.name, i.quantity, i.unit_price "
        "FROM customer_order o JOIN order_item i ON i.order_id = o.id "
        "WHERE o.status = 'paid' "
        "AND o.paid_at >= %(inicio)s::timestamp AT TIME ZONE 'Europe/Lisbon' "
        "AND o.paid_at < (%(inicio)s::date + interval '1 month') AT TIME ZONE 'Europe/Lisbon'",
        {"inicio": inicio},
    ).fetchall()
    despesas = conn.execute(
        "SELECT expense_date, description, category, amount, note FROM expense "
        "WHERE expense_date >= %(inicio)s "
        "AND expense_date < %(inicio)s::date + interval '1 month' "
        "ORDER BY expense_date, id",
        {"inicio": inicio},
    ).fetchall()
    return Response(
        montar_relatorio(ano, mes, hoje, linhas, despesas),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="Contas-{month}.xlsx"',
            # As contas não ficam guardadas na memória do navegador.
            "Cache-Control": "no-store",
        },
    )
