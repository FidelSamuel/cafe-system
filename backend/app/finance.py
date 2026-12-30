from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])


class DailyRevenueOut(BaseModel):
    day: date
    orders: int
    revenue: Decimal


class PaymentsOut(BaseModel):
    day: date
    method: str
    orders: int
    total: Decimal


class MarginOut(BaseModel):
    menu_item_id: int
    name_pt: str
    stock_mode: str
    price: Decimal
    recipe_cost: Decimal
    gross_margin: Decimal
    missing_recipe: bool
    missing_cost: bool  # a receita tem ingredientes sem preço: o custo é maior


class SummaryOut(BaseModel):
    start: date
    end: date
    orders: int
    revenue: Decimal
    expenses: Decimal
    result: Decimal


def _validar_periodo(start: date, end: date) -> None:
    if start > end:
        raise HTTPException(
            status_code=422, detail="O início do período é depois do fim"
        )
    if (end - start).days + 1 > 366:
        raise HTTPException(
            status_code=422, detail="O período máximo é de 366 dias"
        )


@router.get("/finance/daily-revenue", response_model=list[DailyRevenueOut])
def daily_revenue(start: date, end: date, conn: DbConn):
    _validar_periodo(start, end)
    rows = conn.execute(
        "SELECT day, orders, revenue FROM daily_revenue "
        "WHERE day BETWEEN %s AND %s ORDER BY day",
        (start, end),
    ).fetchall()
    return [
        DailyRevenueOut(day=row[0], orders=row[1], revenue=row[2]) for row in rows
    ]


@router.get("/finance/payments", response_model=list[PaymentsOut])
def payments(start: date, end: date, conn: DbConn):
    """O que entrou em cada dia, por forma de pagamento. Serve para fechar a caixa."""
    _validar_periodo(start, end)
    rows = conn.execute(
        "SELECT (o.paid_at AT TIME ZONE 'Europe/Lisbon')::date AS day, "
        "       o.payment_method, COUNT(*), SUM(t.total) "
        "FROM customer_order o JOIN v_order_total t ON t.order_id = o.id "
        "WHERE o.status = 'paid' "
        # O intervalo em horas deixa usar o índice de paid_at.
        "AND o.paid_at >= %s::timestamp AT TIME ZONE 'Europe/Lisbon' "
        "AND o.paid_at < (%s::date + 1)::timestamp AT TIME ZONE 'Europe/Lisbon' "
        "GROUP BY 1, 2 ORDER BY 1, 2",
        (start, end),
    ).fetchall()
    return [
        PaymentsOut(day=row[0], method=row[1], orders=row[2], total=row[3])
        for row in rows
    ]


@router.get("/finance/margins", response_model=list[MarginOut])
def margins(conn: DbConn):
    rows = conn.execute(
        "SELECT mi.id, mi.name_pt, mi.stock_mode, mi.price, "
        "mm.recipe_cost, mm.gross_margin, s.missing_recipe, "
        "EXISTS (SELECT 1 FROM recipe_item r JOIN ingredient g ON g.id = r.ingredient_id "
        "        WHERE r.menu_item_id = mi.id AND g.cost_per_unit = 0) "
        "FROM menu_item mi "
        "JOIN menu_item_margin mm ON mm.id = mi.id "
        "JOIN menu_item_recipe_status s ON s.menu_item_id = mi.id "
        "WHERE mi.active "
        "ORDER BY mi.name_pt, mi.id"
    ).fetchall()
    return [
        MarginOut(
            menu_item_id=row[0],
            name_pt=row[1],
            stock_mode=row[2],
            price=row[3],
            recipe_cost=row[4],
            gross_margin=row[5],
            missing_recipe=row[6],
            missing_cost=row[7],
        )
        for row in rows
    ]


@router.get("/finance/summary", response_model=SummaryOut)
def summary(start: date, end: date, conn: DbConn):
    _validar_periodo(start, end)
    vendas = conn.execute(
        "SELECT COALESCE(SUM(orders), 0), COALESCE(SUM(revenue), 0) "
        "FROM daily_revenue WHERE day BETWEEN %s AND %s",
        (start, end),
    ).fetchone()
    despesas = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expense "
        "WHERE expense_date BETWEEN %s AND %s",
        (start, end),
    ).fetchone()[0]
    receita = vendas[1]
    return SummaryOut(
        start=start,
        end=end,
        orders=int(vendas[0]),
        revenue=receita,
        expenses=despesas,
        result=receita - despesas,
    )
