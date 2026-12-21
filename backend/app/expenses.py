from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StringConstraints

from app.auth import AdminUser, require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])

Categoria = Literal["compras", "pessoal", "renda", "servicos", "outro"]


class ExpenseIn(BaseModel):
    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    amount: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    category: Categoria = "outro"
    expense_date: date | None = None
    note: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None
    ) = None


class ExpenseOut(BaseModel):
    id: int
    description: str
    amount: Decimal
    category: str
    expense_date: date
    note: str | None
    created_by: int | None


_COLUNAS = "id, description, amount, category, expense_date, note, created_by"


def _para_despesa(row) -> ExpenseOut:
    return ExpenseOut(
        id=row[0],
        description=row[1],
        amount=row[2],
        category=row[3],
        expense_date=row[4],
        note=row[5],
        created_by=row[6],
    )


@router.post("/expenses", status_code=201, response_model=ExpenseOut)
def create_expense(body: ExpenseIn, conn: DbConn, admin: AdminUser):
    row = conn.execute(
        "INSERT INTO expense "
        "(description, amount, category, expense_date, note, created_by) "
        "VALUES (%s, %s, %s, "
        "COALESCE(%s, (now() AT TIME ZONE 'Europe/Lisbon')::date), %s, %s) "
        f"RETURNING {_COLUNAS}",
        (
            body.description,
            body.amount,
            body.category,
            body.expense_date,
            body.note,
            admin.id,
        ),
    ).fetchone()
    return _para_despesa(row)


@router.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(
    conn: DbConn,
    start: date | None = None,
    end: date | None = None,
    category: Categoria | None = None,
):
    if start is not None and end is not None and start > end:
        raise HTTPException(
            status_code=422, detail="O início do período é depois do fim"
        )
    condicoes = []
    parametros = []
    if start is not None:
        condicoes.append("expense_date >= %s")
        parametros.append(start)
    if end is not None:
        condicoes.append("expense_date <= %s")
        parametros.append(end)
    if category is not None:
        condicoes.append("category = %s")
        parametros.append(category)
    where = f"WHERE {' AND '.join(condicoes)} " if condicoes else ""
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM expense {where}"
        "ORDER BY expense_date DESC, id DESC",
        parametros,
    ).fetchall()
    return [_para_despesa(row) for row in rows]


@router.get("/expenses/{expense_id}", response_model=ExpenseOut)
def get_expense(expense_id: int, conn: DbConn):
    row = conn.execute(
        f"SELECT {_COLUNAS} FROM expense WHERE id = %s", (expense_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Despesa não encontrada")
    return _para_despesa(row)


@router.put("/expenses/{expense_id}", response_model=ExpenseOut)
def update_expense(expense_id: int, body: ExpenseIn, conn: DbConn):
    row = conn.execute(
        "UPDATE expense SET description = %s, amount = %s, category = %s, "
        "expense_date = COALESCE(%s, expense_date), note = %s "
        f"WHERE id = %s RETURNING {_COLUNAS}",
        (
            body.description,
            body.amount,
            body.category,
            body.expense_date,
            body.note,
            expense_id,
        ),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Despesa não encontrada")
    return _para_despesa(row)


@router.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, conn: DbConn):
    row = conn.execute(
        "DELETE FROM expense WHERE id = %s RETURNING id", (expense_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Despesa não encontrada")
    return Response(status_code=204)
