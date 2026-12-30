import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import StaffUser, require_staff
from app.db import DbConn

router = APIRouter(dependencies=[Depends(require_staff)])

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


class PayTableIn(PayIn):
    expected_total: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class TablePaymentOut(BaseModel):
    table_number: int
    payment_method: PaymentMethod
    total: Decimal
    order_ids: list[int]
    paid_at: datetime


class OrderItemOut(BaseModel):
    menu_item_id: int | None
    name: str
    quantity: int
    unit_price: Decimal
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
    created_at: datetime
    total: Decimal
    items: list[OrderItemOut] = []


def buscar_pedido(conn, order_id: int) -> OrderOut | None:
    row = conn.execute(
        "SELECT id, order_number, table_number, status, payment_method, "
        "notes, stock_deducted, paid_at, created_at "
        "FROM customer_order WHERE id = %s",
        (order_id,),
    ).fetchone()
    if row is None:
        return None
    items = conn.execute(
        "SELECT menu_item_id, name, quantity, unit_price, notes "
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
        created_at=row[8],
        total=total,
        items=[
            OrderItemOut(
                menu_item_id=r[0],
                name=r[1],
                quantity=r[2],
                unit_price=r[3],
                notes=r[4],
            )
            for r in items
        ],
    )


def _descontar_estoque(
    conn,
    order_id: int,
    order_number: str,
    itens: list[dict],
    criado_por: int | None = None,
) -> None:
    """Desconta conforme o stock_mode.

    Ordem fixa: primeiro as unidades prontas (itens em ordem crescente de id) e depois
    os ingredientes em ordem crescente de id. Todos os pedidos travam as linhas na
    mesma ordem, então dois pedidos simultâneos não ficam esperando um pelo outro.
    """
    nota = f"Venda do pedido {order_number}"
    saidas_de_ingredientes = []
    for item in itens:
        if item["stock_mode"] == "batch":
            conn.execute(
                "INSERT INTO item_stock_movement "
                "(menu_item_id, type, quantity, order_id, note, created_by) "
                "VALUES (%s, 'venda', %s, %s, %s, %s)",
                (item["menu_item_id"], -item["quantity"], order_id, nota, criado_por),
            )
        elif item["stock_mode"] == "on_demand":
            for ingredient_id, por_unidade in item["receita"]:
                saidas_de_ingredientes.append(
                    (ingredient_id, item["menu_item_id"], -por_unidade * item["quantity"])
                )
    for ingredient_id, menu_item_id, quantidade in sorted(saidas_de_ingredientes):
        conn.execute(
            "INSERT INTO stock_movement "
            "(ingredient_id, type, quantity, menu_item_id, order_id, note, created_by) "
            "VALUES (%s, 'venda', %s, %s, %s, %s, %s)",
            (ingredient_id, quantidade, menu_item_id, order_id, nota, criado_por),
        )


def criar_pedido(pedido: OrderIn, conn, criado_por: int | None = None):
    # A mesa é travada antes dos itens, na mesma ordem do pedido do tablet.
    mesa = conn.execute(
        "SELECT 1 FROM cafe_table WHERE number = %s AND active FOR KEY SHARE",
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
    for item_in in sorted(pedido.items, key=lambda i: i.menu_item_id):
        row = conn.execute(
            "SELECT id, name_pt, price, stock_mode, available FROM menu_item "
            "WHERE id = %s AND active FOR UPDATE",
            (item_in.menu_item_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Item não encontrado")
        if not row[4]:
            raise HTTPException(status_code=409, detail=f"Item indisponível: {row[1]}")
        receita = conn.execute(
            "SELECT r.ingredient_id, r.quantity, g.cost_per_unit "
            "FROM recipe_item r JOIN ingredient g ON g.id = r.ingredient_id "
            "WHERE r.menu_item_id = %s ORDER BY r.ingredient_id",
            (item_in.menu_item_id,),
        ).fetchall()
        falta_receita = conn.execute(
            "SELECT missing_recipe FROM menu_item_recipe_status "
            "WHERE menu_item_id = %s",
            (item_in.menu_item_id,),
        ).fetchone()[0]
        if falta_receita:
            if row[3] == "batch":
                raise HTTPException(
                    status_code=409,
                    detail=f"O item {row[1]} é produzido em lote e não tem receita",
                )
            raise HTTPException(
                status_code=409,
                detail=f"O item {row[1]} é feito na hora e não tem receita",
            )
        custo = sum((r[1] * r[2] for r in receita), Decimal(0)) if receita else None
        itens.append(
            {
                "menu_item_id": row[0],
                "name": row[1],
                "unit_price": row[2],
                "stock_mode": row[3],
                "quantity": item_in.quantity,
                "notes": item_in.notes,
                "unit_cost": custo,
                "receita": [(r[0], r[1]) for r in receita],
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

    _descontar_estoque(conn, pedido_id, numero, itens, criado_por)
    return buscar_pedido(conn, pedido_id)


@router.post("/orders", status_code=201, response_model=OrderOut)
def create_order(pedido: OrderIn, conn: DbConn, user: StaffUser):
    return criar_pedido(pedido, conn, user.id)


@router.get("/orders", response_model=list[OrderOut])
def list_orders(
    conn: DbConn,
    user: StaffUser,
    status: OrderStatus | None = None,
    table_number: int | None = None,
    only_open: bool = False,
):
    sql = "SELECT id FROM customer_order WHERE 1 = 1"
    params: list = []
    if status is not None:
        sql += " AND status = %s"
        params.append(status)
    if table_number is not None:
        sql += " AND table_number = %s"
        params.append(table_number)
    # Com os pedidos pagos, um funcionário somava as vendas do café.
    if only_open or user.role != "admin":
        sql += " AND status NOT IN ('paid', 'cancelled')"
    sql += " ORDER BY created_at DESC, id DESC"
    rows = conn.execute(sql, params).fetchall()
    return [buscar_pedido(conn, r[0]) for r in rows]


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: int, conn: DbConn, user: StaffUser):
    pedido = buscar_pedido(conn, order_id)
    fechado = pedido is not None and pedido.status in ("paid", "cancelled")
    if pedido is None or (fechado and user.role != "admin"):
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
    except psycopg.errors.RaiseException:
        raise HTTPException(
            status_code=409, detail="Transição de estado inválida"
        )
    return buscar_pedido(conn, order_id)


@router.post("/orders/{order_id}/pay", response_model=OrderOut)
def pay_order(order_id: int, corpo: PayIn, conn: DbConn):
    # Um único UPDATE condicional: só paga quem ainda não está pago nem cancelado.
    # Se dois pagamentos chegarem juntos, o segundo espera, vê o pedido já pago e não altera nada.
    pago = conn.execute(
        "UPDATE customer_order SET status = 'paid', payment_method = %s, paid_at = now() "
        "WHERE id = %s AND status NOT IN ('paid', 'cancelled') RETURNING id",
        (corpo.payment_method, order_id),
    ).fetchone()
    if pago is None:
        estado = conn.execute(
            "SELECT status FROM customer_order WHERE id = %s", (order_id,)
        ).fetchone()
        if estado is None:
            raise HTTPException(status_code=404, detail="Pedido não encontrado")
        if estado[0] == "cancelled":
            raise HTTPException(status_code=409, detail="Este pedido foi cancelado")
        raise HTTPException(status_code=409, detail="Este pedido já foi pago")
    return buscar_pedido(conn, order_id)


@router.post("/tables/{number}/pay", response_model=TablePaymentOut)
def pay_table(number: int, corpo: PayTableIn, conn: DbConn):
    # Com a mesa travada, nenhum pedido novo entra nela até o pagamento terminar.
    mesa = conn.execute(
        "SELECT 1 FROM cafe_table WHERE number = %s FOR UPDATE", (number,)
    ).fetchone()
    if mesa is None:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")
    abertos = conn.execute(
        "SELECT id, status FROM customer_order "
        "WHERE table_number = %s AND status NOT IN ('paid', 'cancelled') "
        "ORDER BY id FOR UPDATE",
        (number,),
    ).fetchall()
    if not abertos:
        raise HTTPException(
            status_code=409, detail="Esta mesa não tem nada por pagar"
        )
    if any(estado != "delivered" for _, estado in abertos):
        raise HTTPException(
            status_code=409, detail="Ainda há pedidos por entregar nesta mesa"
        )
    ids = [pedido_id for pedido_id, _ in abertos]
    total = conn.execute(
        "SELECT SUM(total)::NUMERIC(10,2) FROM v_order_total WHERE order_id = ANY(%s)",
        (ids,),
    ).fetchone()[0]
    if total != corpo.expected_total:
        raise HTTPException(
            status_code=409, detail="A conta mudou. Confirme o novo total."
        )
    pago_em = conn.execute(
        "UPDATE customer_order SET status = 'paid', payment_method = %s, paid_at = now() "
        "WHERE id = ANY(%s) RETURNING paid_at",
        (corpo.payment_method, ids),
    ).fetchone()[0]
    conn.execute(
        "UPDATE waiter_call SET status = 'attended', attended_at = now() "
        "WHERE table_number = %s AND kind = 'bill' AND status = 'pending'",
        (number,),
    )
    return TablePaymentOut(
        table_number=number,
        payment_method=corpo.payment_method,
        total=total,
        order_ids=ids,
        paid_at=pago_em,
    )


@router.post("/orders/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, conn: DbConn, user: StaffUser):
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
    if status in ("preparing", "ready", "delivered") and user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Só o administrador pode cancelar pedido já em preparo",
        )

    depois_do_preparo = status in ("preparing", "ready", "delivered")

    if descontado:
        # Mesma ordem de travas da criação do pedido: primeiro as unidades prontas
        # (por id do item), depois os ingredientes (por id do ingrediente).
        saidas_itens = conn.execute(
            "SELECT menu_item_id, quantity FROM item_stock_movement "
            "WHERE order_id = %s AND type = 'venda' ORDER BY menu_item_id, id",
            (order_id,),
        ).fetchall()
        for menu_item_id, quantidade in saidas_itens:
            conn.execute(
                "INSERT INTO item_stock_movement "
                "(menu_item_id, type, quantity, order_id, note, created_by) "
                "VALUES (%s, 'ajuste', %s, %s, %s, %s)",
                (
                    menu_item_id,
                    -quantidade,
                    order_id,
                    f"Cancelamento do pedido {numero}",
                    user.id,
                ),
            )
            if depois_do_preparo:
                conn.execute(
                    "INSERT INTO item_stock_movement "
                    "(menu_item_id, type, quantity, order_id, note, created_by) "
                    "VALUES (%s, 'desperdicio', %s, %s, %s, %s)",
                    (
                        menu_item_id,
                        quantidade,
                        order_id,
                        f"Desperdício do cancelamento do pedido {numero}",
                        user.id,
                    ),
                )
        saidas = conn.execute(
            "SELECT ingredient_id, quantity, menu_item_id FROM stock_movement "
            "WHERE order_id = %s AND type = 'venda' ORDER BY ingredient_id, id",
            (order_id,),
        ).fetchall()
        for ingredient_id, quantidade, menu_item_id in saidas:
            conn.execute(
                "INSERT INTO stock_movement "
                "(ingredient_id, type, quantity, menu_item_id, order_id, note, created_by) "
                "VALUES (%s, 'ajuste', %s, %s, %s, %s, %s)",
                (
                    ingredient_id,
                    -quantidade,
                    menu_item_id,
                    order_id,
                    f"Cancelamento do pedido {numero}",
                    user.id,
                ),
            )
            if depois_do_preparo:
                conn.execute(
                    "INSERT INTO stock_movement "
                    "(ingredient_id, type, quantity, menu_item_id, order_id, note, created_by) "
                    "VALUES (%s, 'desperdicio', %s, %s, %s, %s, %s)",
                    (
                        ingredient_id,
                        quantidade,
                        menu_item_id,
                        order_id,
                        f"Desperdício do cancelamento do pedido {numero}",
                        user.id,
                    ),
                )

    novo_descontado = descontado and depois_do_preparo

    try:
        conn.execute(
            "UPDATE customer_order SET status = 'cancelled', "
            "stock_deducted = %s WHERE id = %s",
            (novo_descontado, order_id),
        )
    except psycopg.errors.RaiseException:
        raise HTTPException(
            status_code=409, detail="Pedido não pode ser cancelado"
        )
    return buscar_pedido(conn, order_id)
