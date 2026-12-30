from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StringConstraints

from app.auth import require_admin
from app.db import DbConn
from app.translation import Agendar, ler_textos, marcar_automaticas

router = APIRouter(dependencies=[Depends(require_admin)])

Nome = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
]


class CategoryIn(BaseModel):
    name_pt: Nome
    name_en: Nome | None = None
    name_es: Nome | None = None
    sort_order: int = Field(default=0, ge=0, le=1000)


class CategoryOrderIn(BaseModel):
    ids: list[int] = Field(max_length=1000)


class CategoryOut(BaseModel):
    id: int
    name_pt: str
    name_en: str | None
    name_es: str | None
    sort_order: int
    item_count: int
    auto_translated: list[str] = []


_COLUNAS = (
    "c.id, c.name_pt, c.name_en, c.name_es, c.sort_order, "
    "(SELECT count(*) FROM menu_item m "
    "WHERE m.category_id = c.id AND m.active), c.auto_translated"
)


def _para_categoria(row) -> CategoryOut:
    return CategoryOut(
        id=row[0],
        name_pt=row[1],
        name_en=row[2],
        name_es=row[3],
        sort_order=row[4],
        item_count=row[5],
        auto_translated=row[6],
    )


def _buscar(conn, category_id: int):
    return conn.execute(
        f"SELECT {_COLUNAS} FROM category c WHERE c.id = %s", (category_id,)
    ).fetchone()


def _nome_em_uso(conn, name_pt: str, excluir_id: int | None = None) -> bool:
    if excluir_id is None:
        row = conn.execute(
            "SELECT 1 FROM category WHERE lower(name_pt) = lower(%s)",
            (name_pt,),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT 1 FROM category "
            "WHERE lower(name_pt) = lower(%s) AND id <> %s",
            (name_pt, excluir_id),
        ).fetchone()
    return row is not None


@router.post("/categories", status_code=201, response_model=CategoryOut)
def create_category(body: CategoryIn, conn: DbConn, _: Agendar):
    if _nome_em_uso(conn, body.name_pt):
        raise HTTPException(
            status_code=409, detail="Já existe uma categoria com esse nome"
        )
    novo_id = conn.execute(
        "INSERT INTO category (name_pt, name_en, name_es, sort_order) "
        "VALUES (%s, %s, %s, %s) RETURNING id",
        (body.name_pt, body.name_en, body.name_es, body.sort_order),
    ).fetchone()[0]
    return _para_categoria(_buscar(conn, novo_id))


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(conn: DbConn):
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM category c "
        "ORDER BY c.sort_order, c.name_pt, c.id"
    ).fetchall()
    return [_para_categoria(row) for row in rows]


# Tem de vir antes de /categories/{category_id}, senão "order" seria lido como um id.
@router.put("/categories/order", status_code=204)
def reorder_categories(body: CategoryOrderIn, conn: DbConn):
    existentes = conn.execute(
        "SELECT id FROM category ORDER BY id FOR UPDATE"
    ).fetchall()
    # A lista tem de ter todas, uma vez cada: se alguém criou ou apagou uma categoria
    # entretanto, quem está a ordenar estava a olhar para uma lista antiga.
    if sorted(body.ids) != [r[0] for r in existentes]:
        raise HTTPException(
            status_code=409, detail="As categorias mudaram. Veja a lista de novo."
        )
    conn.execute(
        "UPDATE category c SET sort_order = nova.posicao "
        "FROM unnest(%s::int[]) WITH ORDINALITY AS nova(id, posicao) "
        "WHERE c.id = nova.id",
        (body.ids,),
    )
    return Response(status_code=204)


@router.put("/categories/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: int, body: CategoryIn, conn: DbConn, _: Agendar
):
    if _buscar(conn, category_id) is None:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    if _nome_em_uso(conn, body.name_pt, excluir_id=category_id):
        raise HTTPException(
            status_code=409, detail="Já existe uma categoria com esse nome"
        )
    antes = ler_textos(conn, "category", category_id)
    conn.execute(
        "UPDATE category SET name_pt = %s, name_en = %s, name_es = %s, "
        "sort_order = %s WHERE id = %s",
        (body.name_pt, body.name_en, body.name_es, body.sort_order, category_id),
    )
    marcar_automaticas(conn, "category", category_id, antes)
    return _para_categoria(_buscar(conn, category_id))


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, conn: DbConn, move_to: int | None = None):
    existe = conn.execute(
        "SELECT 1 FROM category WHERE id = %s FOR UPDATE", (category_id,)
    ).fetchone()
    if existe is None:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    if move_to is None:
        ativos = conn.execute(
            "SELECT count(*) FROM menu_item "
            "WHERE category_id = %s AND active",
            (category_id,),
        ).fetchone()[0]
        if ativos:
            raise HTTPException(
                status_code=409,
                detail="A categoria tem itens: escolha para onde os mover",
            )
    else:
        if move_to == category_id:
            raise HTTPException(
                status_code=422, detail="O destino tem de ser outra categoria"
            )
        destino = conn.execute(
            "SELECT 1 FROM category WHERE id = %s FOR UPDATE", (move_to,)
        ).fetchone()
        if destino is None:
            raise HTTPException(
                status_code=422, detail="Categoria de destino não encontrada"
            )
        conn.execute(
            "UPDATE menu_item SET category_id = %s WHERE category_id = %s",
            (move_to, category_id),
        )
    conn.execute("DELETE FROM category WHERE id = %s", (category_id,))
    return Response(status_code=204)
