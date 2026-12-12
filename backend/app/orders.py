import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import DbConn

router = APIRouter()

OrderStatus = Literal["pending", "preparing", "ready", "delivered", "paid", "cancelled"]
PaymentMethod = Literal["cash", "card", "mbway"]
AdvanceStatus = Literal["pending", "preparing", "ready", "delivered"]


class OrderItemIn(BaseModel):
    menu_item_id: int
    quantity: int = Field(gt=0, le=100)
    notes: str | None = None


class OrderIn(BaseModel):
    table_number: int = Field(gt=0)
    notes: str | None = None
    items: list[OrderItemIn] = Field(min_length=1)


class StatusIn(BaseModel):
    status: AdvanceStatus


class PayIn(BaseModel):
    payment_method: PaymentMethod


class OrderItemOut(BaseModel):
    menu_item_id: int | None
    name: str
    quantity: int
    unit_price: Decimal
    unit_cost: Decimal | None = None
    notes: str | None = None


class OrderOut(BaseModel):
    id: int
    order_number: str
    table_number: int
    status: str
    payment_method: str | None = None
    notes: str | None = None
    stock_deducted: bool = False
    paid_at: datetime | None = None
    total: Decimal
    items: list[OrderItemOut] = []


def _buscar_pedido(conn, order_id: int) -> OrderOut | None:
    row = conn.execute(
        "SELECT id, order_number, table_number, status, payment_method, "
        "notes, stock_deducted, paid_at "
        "FROM customer_order WHERE id = %s",
        (order_id,),
    ).fetchone()
    if row is None:
        return None
    items = conn.execute(
        "SELECT menu_item_id, name, quantity, unit_price, unit_cost, notes "
        "FROM order_item WHERE order_id = %s ORDER BY id",
        (order_id,),
    ).fetchall()
    total = conn.execute(
        "SELECT total FROM v_order_total WHERE order_id = %s", (order_id,)
    ).fetchone()[0]
    return OrderOut(
        id=row[0],
        order_number=row[1],
        table_number=row[2],
        status=row[3],
        payment_method=row[4],
        notes=row[5],
        stock_deducted=row[6],
        paid_at=row[7],
        total=total,
        items=[
            OrderItemOut(
                menu_item_id=r[0],
                name=r[1],
                quantity=r[2],
                unit_price=r[3],
                unit_cost=r[4],
                notes=r[5],
            )
            for r in items
        ],
    )


def _descontar_estoque(conn, order_id: int, order_number: str, itens: list[dict]) -> bool:
    """Desconta conforme o stock_mode. Devolve True se descontou alguma coisa."""
    descontou = False
    for item in itens:
        modo = item["stock_mode"]
        if modo == "none":
            continue
        descontou = True
        if modo == "on_demand":
            receita = conn.execute(
                "SELECT ingredient_id, quantity FROM recipe_item "
                "WHERE menu_item_id = %s ORDER BY ingredient_id",
                (item["menu_item_id"],),
            ).fetchall()
            for ingredient_id, por_unidade in receita:
                conn.execute(
                    "INSERT INTO stock_movement "
                    "(ingredient_id, type, quantity, menu_item_id, order_id, note) "
                    "VALUES (%s, 'venda', %s, %s, %s, %s)",
                    (
                        ingredient_id,
                        -por_unidade * item["quantity"],
                        item["menu_item_id"],
                        order_id,
                        f"Venda do pedido {order_number}",
                    ),
                )
        elif modo == "batch":
            conn.execute(
                "INSERT INTO item_stock_movement "
                "(menu_item_id, type, quantity, order_id, note) "
                "VALUES (%s, 'venda', %s, %s, %s)",
                (
                    item["menu_item_id"],
                    -item["quantity"],
                    order_id,
                    f"Venda do pedido {order_number}",
                ),
            )
    return descontou


@router.post("/orders", status_code=201, response_model=OrderOut)
def create_order(pedido: OrderIn, conn: DbConn):
    mesa = conn.execute(
        "SELECT 1 FROM cafe_table WHERE number = %s AND active",
        (pedido.table_number,),
    ).fetchone()
    if mesa is None:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")

    ids = [item.menu_item_id for item in pedido.items]
    if len(ids) != len(set(ids)):
        raise HTTPException(
            status_code=422, detail="Item repetido no pedido"
        )

    itens: list[dict] = []
    for item_in in pedido.items:
        row = conn.execute(
            "SELECT id, name_pt, price, stock_mode FROM menu_item "
            "WHERE id = %s AND active AND available FOR UPDATE",
            (item_in.menu_item_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Item não encontrado")
        custo = conn.execute(
            "SELECT SUM(r.quantity * g.cost_per_unit) "
            "FROM recipe_item r JOIN ingredient g ON g.id = r.ingredient_id "
            "WHERE r.menu_item_id = %s",
            (item_in.menu_item_id,),
        ).fetchone()[0]
        itens.append(
            {
                "menu_item_id": row[0],
                "name": row[1],
                "unit_price": row[2],
                "stock_mode": row[3],
                "quantity": item_in.quantity,
                "notes": item_in.notes,
                "unit_cost": custo,
            }
        )

    descontar = any(item["stock_mode"] != "none" for item in itens)
    # order_number precisa ser único já no INSERT. Usamos um valor
    # temporário único e trocamos pelo número final, com o id, na
    # mesma transação. Assim não é preciso uma sequence nova no schema.
    temporario = f"TEMP-{uuid.uuid4().hex}"
    order_id = conn.execute(
        "INSERT INTO customer_order "
        "(order_number, table_number, notes, stock_deducted) "
        "VALUES (%s, %s, %s, %s) RETURNING id, created_at",
        (temporario, pedido.table_number, pedido.notes, descontar),
    ).fetchone()
    pedido_id, criado_em = order_id[0], order_id[1]
    numero = conn.execute(
        "SELECT 'ORD-' || to_char(%s AT TIME ZONE 'Europe/Lisbon', 'YYYYMMDD') "
        "|| '-' || lpad(%s::text, 4, '0')",
        (criado_em, pedido_id),
    ).fetchone()[0]
    conn.execute(
        "UPDATE customer_order SET order_number = %s WHERE id = %s",
        (numero, pedido_id),
    )

    for item in itens:
        conn.execute(
            "INSERT INTO order_item "
            "(order_id, menu_item_id, name, quantity, unit_price, unit_cost, notes) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                pedido_id,
                item["menu_item_id"],
                item["name"],
                item["quantity"],
                item["unit_price"],
                item["unit_cost"],
                item["notes"],
            ),
        )

    _descontar_estoque(conn, pedido_id, numero, itens)
    return _buscar_pedido(conn, pedido_id)


@router.get("/orders", response_model=list[OrderOut])
def list_orders(
    conn: DbConn,
    status: OrderStatus | None = None,
    table_number: int | None = None,
):
    sql = "SELECT id FROM customer_order WHERE 1 = 1"
    params: list = []
    if status is not None:
        sql += " AND status = %s"
        params.append(status)
    if table_number is not None:
        sql += " AND table_number = %s"
        params.append(table_number)
    sql += " ORDER BY created_at DESC, id DESC"
    rows = conn.execute(sql, params).fetchall()
    return [_buscar_pedido(conn, r[0]) for r in rows]


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: int, conn: DbConn):
    pedido = _buscar_pedido(conn, order_id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return pedido


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
def advance_status(order_id: int, corpo: StatusIn, conn: DbConn):
    existe = conn.execute(
        "SELECT 1 FROM customer_order WHERE id = %s", (order_id,)
    ).fetchone()
    if existe is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    try:
        conn.execute(
            "UPDATE customer_order SET status = %s WHERE id = %s",
            (corpo.status, order_id),
        )
    except psycopg.Error:
        raise HTTPException(
            status_code=409, detail="Transição de estado inválida"
        )
    return _buscar_pedido(conn, order_id)


@router.post("/orders/{order_id}/pay", response_model=OrderOut)
def pay_order(order_id: int, corpo: PayIn, conn: DbConn):
    existe = conn.execute(
        "SELECT 1 FROM customer_order WHERE id = %s", (order_id,)
    ).fetchone()
    if existe is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    try:
        conn.execute(
            "UPDATE customer_order SET status = 'paid', "
            "payment_method = %s, paid_at = now() WHERE id = %s",
            (corpo.payment_method, order_id),
        )
    except psycopg.Error:
        raise HTTPException(
            status_code=409, detail="Pedido não pode ser pago neste estado"
        )
    return _buscar_pedido(conn, order_id)


@router.post("/orders/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, conn: DbConn):
    row = conn.execute(
        "SELECT status, stock_deducted, order_number FROM customer_order "
        "WHERE id = %s FOR UPDATE",
        (order_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    status, descontado, numero = row[0], row[1], row[2]
    if status == "paid":
        raise HTTPException(
            status_code=409, detail="Pedido pago não pode ser cancelado"
        )
    if status == "cancelled":
        raise HTTPException(
            status_code=409, detail="Pedido já está cancelado"
        )

    if descontado:
        saidas = conn.execute(
            "SELECT ingredient_id, quantity, menu_item_id FROM stock_movement "
            "WHERE order_id = %s AND type = 'venda'",
            (order_id,),
        ).fetchall()
        for ingredient_id, quantidade, menu_item_id in saidas:
            conn.execute(
                "INSERT INTO stock_movement "
                "(ingredient_id, type, quantity, menu_item_id, order_id, note) "
                "VALUES (%s, 'ajuste', %s, %s, %s, %s)",
                (
                    ingredient_id,
                    -quantidade,
                    menu_item_id,
                    order_id,
                    f"Cancelamento do pedido {numero}",
                ),
            )
        saidas_itens = conn.execute(
            "SELECT menu_item_id, quantity FROM item_stock_movement "
            "WHERE order_id = %s AND type = 'venda'",
            (order_id,),
        ).fetchall()
        for menu_item_id, quantidade in saidas_itens:
            conn.execute(
                "INSERT INTO item_stock_movement "
                "(menu_item_id, type, quantity, order_id, note) "
                "VALUES (%s, 'ajuste', %s, %s, %s)",
                (
                    menu_item_id,
                    -quantidade,
                    order_id,
                    f"Cancelamento do pedido {numero}",
                ),
            )

    try:
        conn.execute(
            "UPDATE customer_order SET status = 'cancelled', "
            "stock_deducted = FALSE WHERE id = %s",
            (order_id,),
        )
    except psycopg.Error:
        raise HTTPException(
            status_code=409, detail="Pedido não pode ser cancelado"
        )
    return _buscar_pedido(conn, order_id)
