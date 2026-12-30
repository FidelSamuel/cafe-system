from decimal import Decimal
from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    StringConstraints,
    model_validator,
)

from app.allergens import gravar_alergenos
from app.auth import AdminUser, require_admin
from app.db import DbConn
from app.photos import EnderecoDaFoto, conferir_foto
from app.translation import Agendar, ler_textos, marcar_automaticas

router = APIRouter(dependencies=[Depends(require_admin)])


def _vazio_e_nada(texto: str | None) -> str | None:
    """Um campo deixado em branco no painel conta como "por traduzir"."""
    return (texto or "").strip() or None


NomeOpcional = Annotated[
    str | None, Field(max_length=120), AfterValidator(_vazio_e_nada)
]
Descricao = Annotated[
    str | None, Field(max_length=1000), AfterValidator(_vazio_e_nada)
]
Preco = Annotated[Decimal, Field(ge=0, max_digits=8, decimal_places=2)]


class MenuItemIn(BaseModel):
    name_pt: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ]
    name_en: NomeOpcional = None
    name_es: NomeOpcional = None
    description_pt: Descricao = None
    description_en: Descricao = None
    description_es: Descricao = None
    category_id: int | None = None
    price: Preco
    stock_mode: Literal["none", "on_demand", "batch"] = "none"
    image_url: EnderecoDaFoto = None
    allergens: list[str] = []
    allergen_free: bool = False

    @model_validator(mode="after")
    def _coerente(self):
        if self.allergen_free and self.allergens:
            raise ValueError("Um item com alérgenos não pode estar livre deles")
        return self


class MenuItemEdit(MenuItemIn):
    """Editar substitui tudo. Os campos que mais custam a perder são obrigatórios:
    um pedido que se esqueça dos alérgenos é recusado, em vez de os apagar."""

    category_id: int | None
    stock_mode: Literal["none", "on_demand", "batch"]
    image_url: EnderecoDaFoto
    allergens: list[str]
    allergen_free: bool


class PriceIn(BaseModel):
    price: Preco


class RecipeLineIn(BaseModel):
    ingredient_id: int
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class RecipeIn(BaseModel):
    # As quantidades são para "recipe_yield" unidades, como se escreve na cozinha.
    recipe_yield: int = Field(default=1, ge=1, le=1000)
    lines: list[RecipeLineIn] = Field(default=[], max_length=100)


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
    missing_recipe: bool = False
    image_url: str | None = None
    allergen_free: bool = False
    missing_allergens: bool = False
    auto_translated: list[str] = []


class MenuItemOut(MenuItemSummary):
    recipe: list[RecipeLineOut] = []
    recipe_yield: int = 1
    allergens: list[str] = []


def _buscar_receita(conn, menu_item_id: int) -> list[RecipeLineOut]:
    rows = conn.execute(
        "SELECT r.ingredient_id, i.name, (r.quantity * m.recipe_yield)::NUMERIC(12,3) "
        "FROM recipe_item r JOIN ingredient i ON i.id = r.ingredient_id "
        "JOIN menu_item m ON m.id = r.menu_item_id "
        "WHERE r.menu_item_id = %s ORDER BY r.ingredient_id",
        (menu_item_id,),
    ).fetchall()
    return [
        RecipeLineOut(ingredient_id=r[0], ingredient_name=r[1], quantity=r[2])
        for r in rows
    ]


def _montar_resumo(row) -> MenuItemSummary:
    return MenuItemSummary(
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
        missing_recipe=row[13],
        image_url=row[14],
        allergen_free=row[15],
        missing_allergens=row[16],
        auto_translated=row[17],
    )


def _montar_item(conn, row) -> MenuItemOut:
    resumo = _montar_resumo(row)
    alergenos = conn.execute(
        "SELECT allergen_code FROM menu_item_allergen "
        "WHERE menu_item_id = %s ORDER BY allergen_code",
        (resumo.id,),
    ).fetchall()
    rende = conn.execute(
        "SELECT recipe_yield FROM menu_item WHERE id = %s", (resumo.id,)
    ).fetchone()[0]
    return MenuItemOut(
        **resumo.model_dump(),
        recipe_yield=rende,
        recipe=_buscar_receita(conn, resumo.id),
        allergens=[r[0] for r in alergenos],
    )


_COLUNAS = (
    "m.id, m.name_pt, m.name_en, m.name_es, m.description_pt, "
    "m.description_en, m.description_es, m.category_id, m.price, "
    "m.stock_mode, m.stock_quantity, m.available, m.active, "
    "s.missing_recipe, m.image_url, m.allergen_free, "
    # Nem alérgenos marcados, nem a confirmação de que não tem nenhum.
    "(NOT m.allergen_free AND NOT EXISTS (SELECT 1 FROM menu_item_allergen a "
    " WHERE a.menu_item_id = m.id)), m.auto_translated"
)


def _buscar_linha(conn, menu_item_id: int):
    return conn.execute(
        f"SELECT {_COLUNAS} FROM menu_item m "
        "JOIN menu_item_recipe_status s ON s.menu_item_id = m.id "
        "WHERE m.id = %s AND m.active",
        (menu_item_id,),
    ).fetchone()


def _gravar_alergenos(conn, menu_item_id: int, item: MenuItemIn) -> None:
    gravar_alergenos(conn, menu_item_id, item.allergens)
    if item.allergen_free:
        conn.execute(
            "UPDATE menu_item SET allergen_free = TRUE WHERE id = %s", (menu_item_id,)
        )


@router.post("/menu-items", status_code=201, response_model=MenuItemOut)
def create_menu_item(item: MenuItemIn, conn: DbConn, _: Agendar):
    conferir_foto(conn, item.image_url)
    try:
        novo_id = conn.execute(
            "INSERT INTO menu_item "
            "(name_pt, name_en, name_es, description_pt, description_en, "
            "description_es, category_id, price, stock_mode, image_url) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
            "RETURNING id",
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
                item.image_url,
            ),
        ).fetchone()[0]
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status_code=422, detail="Categoria inexistente")
    _gravar_alergenos(conn, novo_id, item)
    return _montar_item(conn, _buscar_linha(conn, novo_id))


@router.get("/menu-items", response_model=list[MenuItemSummary])
def list_menu_items(conn: DbConn, archived: bool = False):
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM menu_item m "
        "JOIN menu_item_recipe_status s ON s.menu_item_id = m.id "
        "WHERE m.active = %s ORDER BY m.name_pt, m.id",
        (not archived,),
    ).fetchall()
    return [_montar_resumo(r) for r in rows]


@router.get("/menu-items/{menu_item_id}", response_model=MenuItemOut)
def get_menu_item(menu_item_id: int, conn: DbConn):
    row = _buscar_linha(conn, menu_item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    return _montar_item(conn, row)


def _esvaziar_unidades(conn, menu_item_id: int, user_id: int) -> None:
    """Só os itens feitos em lote têm unidades prontas. Ao deixar de o ser, o que
    sobra sai por um movimento de ajuste, para o histórico explicar a diferença."""
    sobra = conn.execute(
        "SELECT stock_quantity FROM menu_item WHERE id = %s", (menu_item_id,)
    ).fetchone()[0]
    if sobra != 0:
        conn.execute(
            "INSERT INTO item_stock_movement "
            "(menu_item_id, type, quantity, note, created_by) "
            "VALUES (%s, 'ajuste', %s, 'O item deixou de ser feito em lote', %s)",
            (menu_item_id, -sobra, user_id),
        )


@router.put("/menu-items/{menu_item_id}", response_model=MenuItemOut)
def update_menu_item(
    menu_item_id: int,
    item: MenuItemEdit,
    conn: DbConn,
    user: AdminUser,
    _: Agendar,
):
    existe = conn.execute(
        "SELECT 1 FROM menu_item WHERE id = %s AND active FOR UPDATE",
        (menu_item_id,),
    ).fetchone()
    if existe is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    conferir_foto(conn, item.image_url)
    antes = ler_textos(conn, "menu_item", menu_item_id)
    if item.stock_mode != "batch":
        _esvaziar_unidades(conn, menu_item_id, user.id)
    try:
        conn.execute(
            "UPDATE menu_item SET name_pt = %s, name_en = %s, name_es = %s, "
            "description_pt = %s, description_en = %s, description_es = %s, "
            "category_id = %s, price = %s, stock_mode = %s, image_url = %s "
            "WHERE id = %s",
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
                item.image_url,
                menu_item_id,
            ),
        )
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status_code=422, detail="Categoria inexistente")
    _gravar_alergenos(conn, menu_item_id, item)
    marcar_automaticas(conn, "menu_item", menu_item_id, antes)
    return _montar_item(conn, _buscar_linha(conn, menu_item_id))


@router.patch("/menu-items/{menu_item_id}/price", response_model=MenuItemOut)
def change_price(menu_item_id: int, corpo: PriceIn, conn: DbConn):
    # Só o preço: mudar na lista não pode desfazer o que outra pessoa editou no item.
    alterado = conn.execute(
        "UPDATE menu_item SET price = %s WHERE id = %s AND active RETURNING id",
        (corpo.price, menu_item_id),
    ).fetchone()
    if alterado is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    return _montar_item(conn, _buscar_linha(conn, menu_item_id))


def _mudar_arquivo(conn, menu_item_id: int, active: bool) -> Response:
    existe = conn.execute(
        "UPDATE menu_item SET active = %s WHERE id = %s RETURNING id",
        (active, menu_item_id),
    ).fetchone()
    if existe is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    return Response(status_code=204)


@router.post("/menu-items/{menu_item_id}/archive", status_code=204)
def archive_menu_item(menu_item_id: int, conn: DbConn):
    # Esconde, não apaga: os pedidos antigos e as finanças continuam certos.
    return _mudar_arquivo(conn, menu_item_id, active=False)


@router.post("/menu-items/{menu_item_id}/restore", status_code=204)
def restore_menu_item(menu_item_id: int, conn: DbConn):
    return _mudar_arquivo(conn, menu_item_id, active=True)


@router.put("/menu-items/{menu_item_id}/recipe", response_model=MenuItemOut)
def put_recipe(menu_item_id: int, recipe: RecipeIn, conn: DbConn):
    item = conn.execute(
        "SELECT stock_mode FROM menu_item WHERE id = %s AND active FOR UPDATE",
        (menu_item_id,),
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

    por_unidade = [
        (linha.quantity / recipe.recipe_yield).quantize(Decimal("0.000001"))
        for linha in recipe.lines
    ]
    if any(quantidade == 0 for quantidade in por_unidade):
        raise HTTPException(
            status_code=422, detail="Quantidade pequena demais para tantas unidades"
        )
    conn.execute(
        "UPDATE menu_item SET recipe_yield = %s WHERE id = %s",
        (recipe.recipe_yield, menu_item_id),
    )
    conn.execute(
        "DELETE FROM recipe_item WHERE menu_item_id = %s", (menu_item_id,)
    )
    for linha, quantidade in zip(recipe.lines, por_unidade):
        conn.execute(
            "INSERT INTO recipe_item (menu_item_id, ingredient_id, quantity) "
            "VALUES (%s, %s, %s)",
            (menu_item_id, linha.ingredient_id, quantidade),
        )

    row = _buscar_linha(conn, menu_item_id)
    return _montar_item(conn, row)


class CategoryChangeIn(BaseModel):
    category_id: int | None


@router.put(
    "/menu-items/{menu_item_id}/category", response_model=MenuItemOut
)
def put_category(menu_item_id: int, body: CategoryChangeIn, conn: DbConn):
    row = _buscar_linha(conn, menu_item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Item não encontrado")
    if body.category_id is not None:
        existe = conn.execute(
            "SELECT 1 FROM category WHERE id = %s", (body.category_id,)
        ).fetchone()
        if existe is None:
            raise HTTPException(
                status_code=422, detail="Categoria inexistente"
            )
    conn.execute(
        "UPDATE menu_item SET category_id = %s WHERE id = %s",
        (body.category_id, menu_item_id),
    )
    row = _buscar_linha(conn, menu_item_id)
    return _montar_item(conn, row)
