from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StrictBool

from app.auth import require_staff
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_staff)])


class AvailabilityIn(BaseModel):
    available: StrictBool


class AvailabilityOut(BaseModel):
    id: int
    name_pt: str
    category_id: int | None
    category_name_pt: str | None
    image_url: str | None
    available: bool
    missing_recipe: bool
    ready: int | None  # unidades prontas; None quando não se faz em fornadas


_CONSULTA = (
    "SELECT m.id, m.name_pt, c.id, c.name_pt, m.image_url, "
    "m.available, s.missing_recipe, "
    "CASE WHEN m.stock_mode = 'batch' THEN m.stock_quantity END "
    "FROM menu_item m "
    "JOIN menu_item_recipe_status s ON s.menu_item_id = m.id "
    "LEFT JOIN category c ON c.id = m.category_id "
    "WHERE m.active"
)


def _montar(row) -> AvailabilityOut:
    return AvailabilityOut(
        id=row[0],
        name_pt=row[1],
        category_id=row[2],
        category_name_pt=row[3],
        image_url=row[4],
        available=row[5],
        missing_recipe=row[6],
        ready=row[7],
    )


@router.get("/availability", response_model=list[AvailabilityOut])
def list_availability(conn: DbConn):
    rows = conn.execute(
        _CONSULTA
        + " ORDER BY c.sort_order NULLS LAST, c.id NULLS LAST, m.name_pt, m.id"
    ).fetchall()
    return [_montar(r) for r in rows]


@router.patch("/availability/{menu_item_id}", response_model=AvailabilityOut)
def set_availability(menu_item_id: int, corpo: AvailabilityIn, conn: DbConn):
    alterado = conn.execute(
        "UPDATE menu_item SET available = %s WHERE id = %s AND active RETURNING id",
        (corpo.available, menu_item_id),
    ).fetchone()
    if alterado is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    row = conn.execute(_CONSULTA + " AND m.id = %s", (menu_item_id,)).fetchone()
    return _montar(row)
