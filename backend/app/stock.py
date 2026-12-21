from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import AdminUser, require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])


class StockEntryIn(BaseModel):
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=4)
    note: str | None = None


class StockEntryOut(BaseModel):
    id: int
    ingredient_id: int
    quantity: Decimal
    unit_cost: Decimal | None


@router.post(
    "/ingredients/{ingredient_id}/entries",
    status_code=201,
    response_model=StockEntryOut,
)
def create_stock_entry(
    ingredient_id: int, entry: StockEntryIn, conn: DbConn, admin: AdminUser
):
    existe = conn.execute(
        "SELECT 1 FROM ingredient WHERE id = %s", (ingredient_id,)
    ).fetchone()
    if existe is None:
        raise HTTPException(status_code=404, detail="Ingrediente não encontrado")
    row = conn.execute(
        "INSERT INTO stock_movement "
        "(ingredient_id, type, quantity, unit_cost, note, created_by) "
        "VALUES (%s, 'entrada', %s, %s, %s, %s) "
        "RETURNING id, ingredient_id, quantity, unit_cost",
        (ingredient_id, entry.quantity, entry.unit_cost, entry.note, admin.id),
    ).fetchone()
    if entry.unit_cost is not None:
        conn.execute(
            "UPDATE ingredient SET cost_per_unit = %s WHERE id = %s",
            (entry.unit_cost, ingredient_id),
        )
    return StockEntryOut(
        id=row[0], ingredient_id=row[1], quantity=row[2], unit_cost=row[3]
    )