from decimal import Decimal
from typing import Annotated, Literal
from app.auth import require_admin

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])


class MenuItemIn(BaseModel):
    name_pt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    name_en: str | None = None
    name_es: str | None = None
    description_pt: str | None = None
    description_en: str | None = None
    description_es: str | None = None
    category_id: int | None = None
    price: Decimal = Field(ge=0, max_digits=8, decimal_places=2)
    stock_mode: Literal["none", "on_demand", "batch"] = "none"


class RecipeLineIn(BaseModel):
    ingredient_id: int
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class RecipeIn(BaseModel):
    lines: list[RecipeLineIn] = []


class RecipeLineOut(BaseModel):
    ingredient_id: int
    ingredient_name: str
    quantity: Decimal


class MenuItemSummary(BaseModel):
    id: int
    name_pt: str
    name_en: str | None = None
    name_es: str | None = None
    description_pt: str | None = None
    description_en: str | None = None
    description_es: str | None = None
    category_id: int | None = None
    price: Decimal
    stock_mode: str
    stock_quantity: int
    available: bool = True
    active: bool = True


class MenuItemOut(MenuItemSummary):
    recipe: list[RecipeLineOut] = []


def _buscar_receita(conn, menu_item_id: int) -> list[RecipeLineOut]:
    rows = conn.execute(
        "SELECT r.ingredient_id, i.name, r.quantity "
        "FROM recipe_item r JOIN ingredient i ON i.id = r.ingredient_id "
        "WHERE r.menu_item_id = %s ORDER BY r.ingredient_id",
        (menu_item_id,),
    ).fetchall()
    return [
        RecipeLineOut(ingredient_id=r[0], ingredient_name=r[1], quantity=r[2])
        for r in rows
    ]


def _montar_item(row, recipe: list[RecipeLineOut]) -> MenuItemOut:
    return MenuItemOut(
        id=row[0],
        name_pt=row[1],
        name_en=row[2],
        name_es=row[3],
        description_pt=row[4],
        description_en=row[5],
        description_es=row[6],
        category_id=row[7],
        price=row[8],
        stock_mode=row[9],
        stock_quantity=row[10],
        available=row[11],
        active=row[12],
        recipe=recipe,
    )


_COLUNAS = (
    "id, name_pt, name_en, name_es, description_pt, description_en, "
    "description_es, category_id, price, stock_mode, stock_quantity, "
    "available, active"
)


@router.post("/menu-items", status_code=201, response_model=MenuItemOut)
def create_menu_item(item: MenuItemIn, conn: DbConn):
    try:
        row = conn.execute(
            f"INSERT INTO menu_item "
            f"(name_pt, name_en, name_es, description_pt, description_en, "
            f"description_es, category_id, price, stock_mode) "
            f"VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) "
            f"RETURNING {_COLUNAS}",
            (
                item.name_pt,
                item.name_en,
                item.name_es,
                item.description_pt,
                item.description_en,
                item.description_es,
                item.category_id,
                item.price,
                item.stock_mode,
            ),
        ).fetchone()
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status_code=422, detail="Categoria inexistente")
    return _montar_item(row, [])


@router.get("/menu-items", response_model=list[MenuItemSummary])
def list_menu_items(conn: DbConn):
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM menu_item WHERE active ORDER BY name_pt"
    ).fetchall()
    return [_montar_item(r, []) for r in rows]


@router.get("/menu-items/{menu_item_id}", response_model=MenuItemOut)
def get_menu_item(menu_item_id: int, conn: DbConn):
    row = conn.execute(
        f"SELECT {_COLUNAS} FROM menu_item WHERE id = %s AND active", (menu_item_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    return _montar_item(row, _buscar_receita(conn, menu_item_id))


@router.put("/menu-items/{menu_item_id}/recipe", response_model=MenuItemOut)
def put_recipe(menu_item_id: int, recipe: RecipeIn, conn: DbConn):
    item = conn.execute(
        "SELECT stock_mode FROM menu_item WHERE id = %s AND active", (menu_item_id,)
    ).fetchone()
    if item is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    if item[0] == "none":
        raise HTTPException(
            status_code=409, detail="O item não controla estoque"
        )

    ids = [linha.ingredient_id for linha in recipe.lines]
    if len(ids) != len(set(ids)):
        raise HTTPException(
            status_code=422, detail="Ingrediente repetido na receita"
        )

    for ingredient_id in ids:
        existe = conn.execute(
            "SELECT 1 FROM ingredient WHERE id = %s", (ingredient_id,)
        ).fetchone()
        if existe is None:
            raise HTTPException(
                status_code=422,
                detail=f"Ingrediente {ingredient_id} não encontrado",
            )

    conn.execute(
        "DELETE FROM recipe_item WHERE menu_item_id = %s", (menu_item_id,)
    )
    for linha in recipe.lines:
        conn.execute(
            "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) "
            "VALUES (%s, %s, %s)",
            (menu_item_id, linha.ingredient_id, linha.quantity),
        )

    row = conn.execute(
        f"SELECT {_COLUNAS} FROM menu_item WHERE id = %s", (menu_item_id,)
    ).fetchone()
    return _montar_item(row, _buscar_receita(conn, menu_item_id))