from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.auth import require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])


class StockChangeOut(BaseModel):
    kind: Literal["ingredient", "item"]
    id: int
    name: str
    unit: str
    type: str
    quantity: Decimal
    unit_cost: Decimal | None
    note: str | None
    order_number: str | None
    created_by: str | None
    created_at: datetime


@router.get("/stock/history", response_model=list[StockChangeOut])
def stock_history(conn: DbConn, limit: Annotated[int, Query(ge=1, le=500)] = 100):
    """As últimas mudanças, dos ingredientes e dos produtos prontos, juntas."""
    rows = conn.execute(
        "SELECT x.kind, x.id, x.name, x.unit, x.type, x.quantity, x.unit_cost, "
        "       x.note, o.order_number, COALESCE(u.name, u.email), x.created_at "
        "FROM ("
        "  SELECT 'ingredient' AS kind, m.id, i.name, i.unit, m.type, m.quantity, "
        "         m.unit_cost, m.note, m.order_id, m.created_by, m.created_at "
        "  FROM stock_movement m JOIN ingredient i ON i.id = m.ingredient_id "
        "  UNION ALL "
        "  SELECT 'item', m.id, i.name_pt, 'un', m.type, m.quantity, "
        "         NULL, m.note, m.order_id, m.created_by, m.created_at "
        "  FROM item_stock_movement m JOIN menu_item i ON i.id = m.menu_item_id"
        ") x "
        "LEFT JOIN customer_order o ON o.id = x.order_id "
        "LEFT JOIN app_user u ON u.id = x.created_by "
        "ORDER BY x.created_at DESC, x.kind, x.id DESC LIMIT %s",
        (limit,),
    ).fetchall()
    campos = StockChangeOut.model_fields
    return [StockChangeOut(**dict(zip(campos, row))) for row in rows]
