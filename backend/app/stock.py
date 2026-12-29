from decimal import Decimal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.auth import AdminUser, require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])

SEIS_CASAS = Decimal("0.000001")


class StockEntryIn(BaseModel):
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    # Uma das duas formas: o preço de cada g/ml/un, ou o total do talão.
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=6)
    total_paid: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    add_expense: bool = False
    note: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _coerente(self):
        if self.unit_cost is not None and self.total_paid is not None:
            raise ValueError("Indique o preço por unidade ou o total, não os dois")
        if self.add_expense and self.total_paid is None:
            raise ValueError("Para juntar às despesas é preciso o total pago")
        return self


class StockEntryOut(BaseModel):
    id: int
    ingredient_id: int
    quantity: Decimal
    unit_cost: Decimal | None
    stock: Decimal
    expense_id: int | None = None


class CountIn(BaseModel):
    counted: Decimal = Field(ge=0, max_digits=12, decimal_places=3)


class CountOut(BaseModel):
    before: Decimal
    counted: Decimal
    difference: Decimal


class ItemCountIn(BaseModel):
    counted: int = Field(ge=0, le=100000)


class ItemCountOut(BaseModel):
    before: int
    counted: int
    difference: int


def _escrever(quantidade: Decimal, unidade: str) -> str:
    """2000 g -> "2 kg"; 1500 ml -> "1,5 L"; 12 un -> "12 un."."""
    maior = {"g": "kg", "ml": "L"}.get(unidade)
    if maior and quantidade >= 1000:
        quantidade, unidade = quantidade / 1000, maior
    elif unidade == "un":
        unidade = "un."
    return f"{quantidade.normalize():f}".replace(".", ",") + f" {unidade}"


@router.post(
    "/ingredients/{ingredient_id}/entries",
    status_code=201,
    response_model=StockEntryOut,
)
def create_stock_entry(
    ingredient_id: int, entry: StockEntryIn, conn: DbConn, admin: AdminUser
):
    ingrediente = conn.execute(
        "SELECT name, unit FROM ingredient WHERE id = %s FOR UPDATE", (ingredient_id,)
    ).fetchone()
    if ingrediente is None:
        raise HTTPException(status_code=404, detail="Ingrediente não encontrado")
    nome, unidade = ingrediente

    custo = entry.unit_cost
    if entry.total_paid is not None:
        custo = (entry.total_paid / entry.quantity).quantize(SEIS_CASAS)
    try:
        movimento = conn.execute(
            "INSERT INTO stock_movement "
            "(ingredient_id, type, quantity, unit_cost, note, created_by) "
            "VALUES (%s, 'entrada', %s, %s, %s, %s) RETURNING id, quantity, unit_cost",
            (ingredient_id, entry.quantity, custo, entry.note, admin.id),
        ).fetchone()
        if custo is not None:
            conn.execute(
                "UPDATE ingredient SET cost_per_unit = %s WHERE id = %s",
                (custo, ingredient_id),
            )
    except psycopg.errors.NumericValueOutOfRange:
        raise HTTPException(status_code=422, detail="Quantidade ou preço grande demais")

    despesa = None
    if entry.add_expense:
        # Na mesma transação: ou ficam as duas, ou não fica nenhuma.
        despesa = conn.execute(
            "INSERT INTO expense (description, amount, category, expense_date, created_by) "
            "VALUES (%s, %s, 'compras', (now() AT TIME ZONE 'Europe/Lisbon')::date, %s) "
            "RETURNING id",
            (
                f"{nome}, {_escrever(entry.quantity, unidade)}",
                entry.total_paid,
                admin.id,
            ),
        ).fetchone()[0]
    stock = conn.execute(
        "SELECT stock FROM ingredient WHERE id = %s", (ingredient_id,)
    ).fetchone()[0]
    return StockEntryOut(
        id=movimento[0],
        ingredient_id=ingredient_id,
        quantity=movimento[1],
        unit_cost=movimento[2],
        stock=stock,
        expense_id=despesa,
    )


@router.post("/ingredients/{ingredient_id}/count", response_model=CountOut)
def count_ingredient(
    ingredient_id: int, corpo: CountIn, conn: DbConn, admin: AdminUser
):
    # Com a linha travada, uma venda a meio espera: a diferença sai certa.
    row = conn.execute(
        "SELECT stock FROM ingredient WHERE id = %s AND active FOR UPDATE",
        (ingredient_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ingrediente não encontrado")
    diferenca = corpo.counted - row[0]
    if diferenca != 0:
        conn.execute(
            "INSERT INTO stock_movement (ingredient_id, type, quantity, note, created_by) "
            "VALUES (%s, 'ajuste', %s, 'Contagem', %s)",
            (ingredient_id, diferenca, admin.id),
        )
    return CountOut(before=row[0], counted=corpo.counted, difference=diferenca)


@router.post("/menu-items/{menu_item_id}/count", response_model=ItemCountOut)
def count_menu_item(
    menu_item_id: int, corpo: ItemCountIn, conn: DbConn, admin: AdminUser
):
    row = conn.execute(
        "SELECT stock_quantity, stock_mode FROM menu_item "
        "WHERE id = %s AND active FOR UPDATE",
        (menu_item_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    if row[1] != "batch":
        raise HTTPException(status_code=409, detail="O item não é produzido em lote")
    diferenca = corpo.counted - row[0]
    if diferenca != 0:
        conn.execute(
            "INSERT INTO item_stock_movement "
            "(menu_item_id, type, quantity, note, created_by) "
            "VALUES (%s, 'ajuste', %s, 'Contagem', %s)",
            (menu_item_id, diferenca, admin.id),
        )
    return ItemCountOut(before=row[0], counted=corpo.counted, difference=diferenca)
