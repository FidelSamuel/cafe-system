from decimal import Decimal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import AdminUser, require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])


class ProductionIn(BaseModel):
    quantity: int = Field(gt=0, le=10000)


class ConsumedOut(BaseModel):
    ingredient_id: int
    quantity: Decimal


class ProductionOut(BaseModel):
    menu_item_id: int
    quantity: int
    stock_quantity: int
    consumed: list[ConsumedOut]


@router.post(
    "/menu-items/{menu_item_id}/production",
    status_code=201,
    response_model=ProductionOut,
)
def produce_menu_item(
    menu_item_id: int, production: ProductionIn, conn: DbConn, admin: AdminUser
):
    item = conn.execute(
        "SELECT stock_mode FROM menu_item WHERE id = %s AND active", (menu_item_id,)
    ).fetchone()
    if item is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    if item[0] != "batch":
        raise HTTPException(status_code=409, detail="O item não é produzido em lote")

    recipe = conn.execute(
        "SELECT ingredient_id, quantity FROM recipe_item "
        "WHERE menu_item_id = %s ORDER BY ingredient_id",
        (menu_item_id,),
    ).fetchall()
    if not recipe:
        raise HTTPException(status_code=409, detail="O item não tem receita")

    try:
        conn.execute(
            "INSERT INTO item_stock_movement "
            "(menu_item_id, type, quantity, created_by) "
            "VALUES (%s, 'producao', %s, %s)",
            (menu_item_id, production.quantity, admin.id),
        )
        consumed = []
        for ingredient_id, per_unit in recipe:
            total = per_unit * production.quantity
            conn.execute(
                "INSERT INTO stock_movement "
                "(ingredient_id, type, quantity, menu_item_id, created_by) "
                "VALUES (%s, 'producao', %s, %s, %s)",
                (ingredient_id, -total, menu_item_id, admin.id),
            )
            consumed.append(ConsumedOut(ingredient_id=ingredient_id, quantity=total))
    except psycopg.errors.NumericValueOutOfRange:
        raise HTTPException(status_code=422, detail="Quantidade grande demais para o lote")

    stock_quantity = conn.execute(
        "SELECT stock_quantity FROM menu_item WHERE id = %s", (menu_item_id,)
    ).fetchone()[0]
    return ProductionOut(
        menu_item_id=menu_item_id,
        quantity=production.quantity,
        stock_quantity=stock_quantity,
        consumed=consumed,
    )