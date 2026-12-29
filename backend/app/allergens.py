
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.db import DbConn
from app.auth import require_admin

router = APIRouter()


class AllergenOut(BaseModel):
    code: str
    name_pt: str
    name_en: str
    name_es: str


class AllergensIn(BaseModel):
    codes: list[str]


def _para_alergeno(r) -> AllergenOut:
    return AllergenOut(code=r[0], name_pt=r[1], name_en=r[2], name_es=r[3])


@router.get("/allergens", response_model=list[AllergenOut])
def list_allergens(conn: DbConn):
    rows = conn.execute(
        "SELECT code, name_pt, name_en, name_es FROM allergen ORDER BY code"
    ).fetchall()
    return [_para_alergeno(r) for r in rows]


@router.put("/menu-items/{menu_item_id}/allergens", response_model=list[AllergenOut], dependencies=[Depends(require_admin)])
def set_allergens(menu_item_id: int, corpo: AllergensIn, conn: DbConn):
    item = conn.execute(
        "SELECT 1 FROM menu_item WHERE id = %s AND active", (menu_item_id,)
    ).fetchone()
    if item is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    gravar_alergenos(conn, menu_item_id, corpo.codes)
    rows = conn.execute(
        "SELECT a.code, a.name_pt, a.name_en, a.name_es FROM menu_item_allergen m "
        "JOIN allergen a ON a.code = m.allergen_code WHERE m.menu_item_id = %s ORDER BY a.code",
        (menu_item_id,),
    ).fetchall()
    return [_para_alergeno(r) for r in rows]


def gravar_alergenos(conn, menu_item_id: int, codes: list[str]) -> None:
    """Troca a lista de alérgenos de um item já conferido.

    Mexer na lista anula a confirmação "não tem nenhum": tem de ser dada de novo.
    """
    conn.execute(
        "UPDATE menu_item SET allergen_free = FALSE WHERE id = %s AND allergen_free",
        (menu_item_id,),
    )
    vistos = set()
    for codigo in codes:
        if codigo in vistos:
            raise HTTPException(status_code=422, detail=f"Alérgeno repetido: {codigo}")
        vistos.add(codigo)
    existentes = {
        r[0]
        for r in conn.execute(
            "SELECT code FROM allergen WHERE code = ANY(%s)", (codes,)
        ).fetchall()
    }
    for codigo in codes:
        if codigo not in existentes:
            raise HTTPException(status_code=422, detail=f"Alérgeno inexistente: {codigo}")

    conn.execute("DELETE FROM menu_item_allergen WHERE menu_item_id = %s", (menu_item_id,))
    for codigo in sorted(codes):
        conn.execute(
            "INSERT INTO menu_item_allergen (menu_item_id, allergen_code) VALUES (%s, %s)",
            (menu_item_id, codigo),
        )
