from decimal import Decimal
from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from app.auth import require_admin
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])

Minimo = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]


class IngredientIn(BaseModel):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ]
    unit: Literal["g", "ml", "un"] = "g"
    min_stock: Minimo = Decimal(0)


class IngredientEdit(IngredientIn):
    """Editar substitui tudo, por isso nada fica com um valor por omissão."""

    unit: Literal["g", "ml", "un"]
    min_stock: Minimo


class IngredientOut(BaseModel):
    id: int
    name: str
    unit: str
    stock: Decimal
    min_stock: Decimal
    cost_per_unit: Decimal
    low: bool


# "low" repete a regra da view low_stock_ingredient, menos para quem não tem mínimo:
# um ingrediente acabado de criar, ainda a zero, não é um alarme.
_COLUNAS = (
    "id, name, unit, stock, min_stock, cost_per_unit, "
    "(stock < 0 OR (min_stock > 0 AND stock <= min_stock))"
)


def _montar(row) -> IngredientOut:
    return IngredientOut(
        id=row[0],
        name=row[1],
        unit=row[2],
        stock=row[3],
        min_stock=row[4],
        cost_per_unit=row[5],
        low=row[6],
    )


@router.post("/ingredients", status_code=201, response_model=IngredientOut)
def create_ingredient(ingredient: IngredientIn, conn: DbConn):
    try:
        row = conn.execute(
            "INSERT INTO ingredient (name, unit, min_stock) VALUES (%s, %s, %s) "
            f"RETURNING {_COLUNAS}",
            (ingredient.name, ingredient.unit, ingredient.min_stock),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409, detail="Já existe um ingrediente com esse nome"
        )
    return _montar(row)


@router.get("/ingredients", response_model=list[IngredientOut])
def list_ingredients(conn: DbConn):
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM ingredient WHERE active ORDER BY name"
    ).fetchall()
    return [_montar(r) for r in rows]


@router.get("/ingredients/{ingredient_id}", response_model=IngredientOut)
def get_ingredient(ingredient_id: int, conn: DbConn):
    row = conn.execute(
        f"SELECT {_COLUNAS} FROM ingredient WHERE id = %s", (ingredient_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ingrediente não encontrado")
    return _montar(row)


@router.put("/ingredients/{ingredient_id}", response_model=IngredientOut)
def update_ingredient(ingredient_id: int, corpo: IngredientEdit, conn: DbConn):
    atual = conn.execute(
        "SELECT unit FROM ingredient WHERE id = %s AND active FOR UPDATE",
        (ingredient_id,),
    ).fetchone()
    if atual is None:
        raise HTTPException(status_code=404, detail="Ingrediente não encontrado")
    if atual[0] != corpo.unit:
        # 500 gramas não passam a 500 mililitros só por mudar a etiqueta.
        usado = conn.execute(
            "SELECT EXISTS (SELECT 1 FROM stock_movement WHERE ingredient_id = %(id)s) "
            "OR EXISTS (SELECT 1 FROM recipe_item WHERE ingredient_id = %(id)s)",
            {"id": ingredient_id},
        ).fetchone()[0]
        if usado:
            raise HTTPException(
                status_code=409,
                detail="A medida não pode mudar: já há compras ou receitas com ela",
            )
    try:
        row = conn.execute(
            "UPDATE ingredient SET name = %s, unit = %s, min_stock = %s "
            f"WHERE id = %s RETURNING {_COLUNAS}",
            (corpo.name, corpo.unit, corpo.min_stock, ingredient_id),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409, detail="Já existe um ingrediente com esse nome"
        )
    return _montar(row)
