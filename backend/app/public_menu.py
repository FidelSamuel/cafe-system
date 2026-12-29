from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel

from app.allergens import AllergenOut
from app.db import DbConn

router = APIRouter()


class PublicCategoryOut(BaseModel):
    id: int
    name_pt: str
    name_en: str | None
    name_es: str | None
    sort_order: int


class PublicItemOut(BaseModel):
    id: int
    name_pt: str
    name_en: str | None
    name_es: str | None
    description_pt: str | None
    description_en: str | None
    description_es: str | None
    price: Decimal
    image_url: str | None
    category: PublicCategoryOut | None
    allergens: list[AllergenOut]
    allergen_free: bool


@router.get("/public/menu", response_model=list[PublicItemOut])
def public_menu(conn: DbConn):
    itens = conn.execute(
        "SELECT m.id, m.name_pt, m.name_en, m.name_es, m.description_pt, "
        "m.description_en, m.description_es, m.price, m.image_url, "
        "c.id, c.name_pt, c.name_en, c.name_es, c.sort_order, "
        "m.allergen_free "
        "FROM menu_item m "
        "JOIN menu_item_recipe_status s ON s.menu_item_id = m.id "
        "LEFT JOIN category c ON c.id = m.category_id "
        "WHERE m.active AND m.available AND NOT s.missing_recipe "
        "ORDER BY m.name_pt, m.id"
    ).fetchall()
    ids = [r[0] for r in itens]
    por_item: dict[int, list[AllergenOut]] = {i: [] for i in ids}
    if ids:
        rows = conn.execute(
            "SELECT m.menu_item_id, a.code, a.name_pt, a.name_en, a.name_es "
            "FROM menu_item_allergen m JOIN allergen a ON a.code = m.allergen_code "
            "WHERE m.menu_item_id = ANY(%s) ORDER BY a.code",
            (ids,),
        ).fetchall()
        for r in rows:
            por_item[r[0]].append(AllergenOut(code=r[1], name_pt=r[2], name_en=r[3], name_es=r[4]))
    return [
        PublicItemOut(
            id=r[0], name_pt=r[1], name_en=r[2], name_es=r[3],
            description_pt=r[4], description_en=r[5], description_es=r[6],
            price=r[7], image_url=r[8],
            category=(
                PublicCategoryOut(
                    id=r[9], name_pt=r[10], name_en=r[11],
                    name_es=r[12], sort_order=r[13],
                )
                if r[9] is not None
                else None
            ),
            allergens=por_item[r[0]],
            allergen_free=r[14],
        )
        for r in itens
    ]
