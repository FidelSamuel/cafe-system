from decimal import Decimal
from typing import Annotated, Literal
from app.auth import require_admin

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints


from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_admin)])


class IngredientIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    unit: Literal["g", "ml", "un"] = "g"


class IngredientOut(BaseModel):
    id: int
    name: str
    unit: str
    stock: Decimal


@router.post("/ingredients", status_code=201, response_model=IngredientOut)
def create_ingredient(ingredient: IngredientIn, conn: DbConn):
    try:
        row = conn.execute(
            "INSERT INTO ingredient (name, unit) VALUES (%s, %s) RETURNING id, name, unit, stock",
            (ingredient.name, ingredient.unit),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="Já existe um ingrediente com esse nome")
    return IngredientOut(id=row[0], name=row[1], unit=row[2], stock=row[3])


@router.get("/ingredients", response_model=list[IngredientOut])
def list_ingredients(conn: DbConn):
    rows = conn.execute("SELECT id, name, unit, stock FROM ingredient ORDER BY name").fetchall()
    return [IngredientOut(id=r[0], name=r[1], unit=r[2], stock=r[3]) for r in rows]


@router.get("/ingredients/{ingredient_id}", response_model=IngredientOut)
def get_ingredient(ingredient_id: int, conn: DbConn):
    row = conn.execute(
        "SELECT id, name, unit, stock FROM ingredient WHERE id = %s", (ingredient_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ingrediente não encontrado")
    return IngredientOut(id=row[0], name=row[1], unit=row[2], stock=row[3])