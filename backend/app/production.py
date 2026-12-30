from decimal import Decimal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import StaffUser, require_staff
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_staff)])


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


class ItemCountIn(BaseModel):
    counted: int = Field(ge=0, le=100000)


class ItemCountOut(BaseModel):
    before: int
    counted: int
    difference: int


class ProductionLineOut(BaseModel):
    ingredient_id: int
    name: str
    unit: str
    per_unit: Decimal
    stock: Decimal


class ProducibleOut(BaseModel):
    id: int
    name_pt: str
    image_url: str | None
    stock_quantity: int
    recipe_yield: int
    recipe: list[ProductionLineOut]


@router.get("/production", response_model=list[ProducibleOut])
def list_producible(conn: DbConn):
    """O que se faz em fornadas e o que cada unidade gasta. Sem custos: o balcão vê isto."""
    itens = conn.execute(
        "SELECT id, name_pt, image_url, stock_quantity, recipe_yield FROM menu_item "
        "WHERE active AND stock_mode = 'batch' ORDER BY name_pt, id"
    ).fetchall()
    linhas = conn.execute(
        "SELECT r.menu_item_id, i.id, i.name, i.unit, r.quantity, i.stock "
        "FROM recipe_item r JOIN ingredient i ON i.id = r.ingredient_id "
        "WHERE r.menu_item_id = ANY(%s) ORDER BY i.name",
        ([item[0] for item in itens],),
    ).fetchall()
    receitas: dict[int, list[ProductionLineOut]] = {item[0]: [] for item in itens}
    for linha in linhas:
        receitas[linha[0]].append(
            ProductionLineOut(
                ingredient_id=linha[1],
                name=linha[2],
                unit=linha[3],
                per_unit=linha[4],
                stock=linha[5],
            )
        )
    return [
        ProducibleOut(
            id=item[0],
            name_pt=item[1],
            image_url=item[2],
            stock_quantity=item[3],
            recipe_yield=item[4],
            recipe=receitas[item[0]],
        )
        for item in itens
    ]


@router.post(
    "/menu-items/{menu_item_id}/production",
    status_code=201,
    response_model=ProductionOut,
)
def produce_menu_item(
    menu_item_id: int, production: ProductionIn, conn: DbConn, user: StaffUser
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
            (menu_item_id, production.quantity, user.id),
        )
        consumed = []
        for ingredient_id, per_unit in recipe:
            total = (per_unit * production.quantity).quantize(Decimal("0.001"))
            if total == 0:
                continue  # menos de um miligrama: não chega a mexer no stock
            conn.execute(
                "INSERT INTO stock_movement "
                "(ingredient_id, type, quantity, menu_item_id, created_by) "
                "VALUES (%s, 'producao', %s, %s, %s)",
                (ingredient_id, -total, menu_item_id, user.id),
            )
            consumed.append(ConsumedOut(ingredient_id=ingredient_id, quantity=total))
    except psycopg.errors.NumericValueOutOfRange:
        raise HTTPException(status_code=422, detail="Quantidade grande demais para o lote")

    # Se tinha sido dado como esgotado, uma fornada nova põe-no outra vez à venda.
    stock_quantity = conn.execute(
        "UPDATE menu_item SET available = true WHERE id = %s RETURNING stock_quantity",
        (menu_item_id,),
    ).fetchone()[0]
    return ProductionOut(
        menu_item_id=menu_item_id,
        quantity=production.quantity,
        stock_quantity=stock_quantity,
        consumed=consumed,
    )


@router.post("/menu-items/{menu_item_id}/count", response_model=ItemCountOut)
def count_menu_item(
    menu_item_id: int, corpo: ItemCountIn, conn: DbConn, user: StaffUser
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
            (menu_item_id, diferenca, user.id),
        )
    return ItemCountOut(before=row[0], counted=corpo.counted, difference=diferenca)
