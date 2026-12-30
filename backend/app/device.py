from datetime import datetime
from decimal import Decimal
from typing import Annotated, TypeAlias
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field

from app.auth import require_admin
from app.db import DbConn
from app.orders import (
    OrderIn,
    OrderItemIn,
    OrderItemOut,
    OrderOut,
    criar_pedido,
    buscar_pedido,
)
from app.security import hash_token, new_token
from app.waiter_calls import WaiterCallIn, WaiterCallOut, create_call, list_calls

router = APIRouter()

MAX_PENDENTES_POR_MESA = 5


class DeviceTokenOut(BaseModel):
    number: int
    token: str


class DeviceOrderItemIn(BaseModel):
    menu_item_id: int
    quantity: int = Field(ge=1, le=20)
    notes: str | None = Field(default=None, max_length=200)


class DeviceOrderIn(BaseModel):
    notes: str | None = Field(default=None, max_length=200)
    items: list[DeviceOrderItemIn] = Field(min_length=1, max_length=30)
    client_key: UUID | None = None


class DeviceOrderOut(BaseModel):
    id: int
    order_number: str
    table_number: int
    status: str
    notes: str | None
    created_at: datetime
    total: Decimal
    items: list[OrderItemOut]


class BillOut(BaseModel):
    table_number: int
    total_due: Decimal
    open_orders: int


def _para_cliente(pedido: OrderOut) -> DeviceOrderOut:
    return DeviceOrderOut(
        id=pedido.id,
        order_number=pedido.order_number,
        table_number=pedido.table_number,
        status=pedido.status,
        notes=pedido.notes,
        created_at=pedido.created_at,
        total=pedido.total,
        items=pedido.items,
    )


def get_device_table(
    conn: DbConn,
    x_device_token: Annotated[str | None, Header()] = None,
) -> int:
    if not x_device_token:
        raise HTTPException(status_code=401, detail="Token de mesa ausente")
    row = conn.execute(
        "SELECT number FROM cafe_table "
        "WHERE device_token_hash = %s AND active",
        (hash_token(x_device_token),),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Token de mesa inválido")
    return row[0]


DeviceTable: TypeAlias = Annotated[int, Depends(get_device_table)]


@router.post(
    "/tables/{number}/device-token",
    status_code=201,
    response_model=DeviceTokenOut,
    dependencies=[Depends(require_admin)],
)
def generate_device_token(number: int, conn: DbConn):
    token = new_token()
    row = conn.execute(
        "UPDATE cafe_table SET device_token_hash = %s "
        "WHERE number = %s AND active RETURNING number",
        (hash_token(token), number),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")
    return DeviceTokenOut(number=row[0], token=token)


@router.delete(
    "/tables/{number}/device-token",
    status_code=204,
    dependencies=[Depends(require_admin)],
)
def revoke_device_token(number: int, conn: DbConn):
    row = conn.execute(
        "UPDATE cafe_table SET device_token_hash = NULL "
        "WHERE number = %s RETURNING number",
        (number,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")
    return Response(status_code=204)


@router.post("/device/orders", status_code=201, response_model=DeviceOrderOut)
def create_device_order(
    corpo: DeviceOrderIn, conn: DbConn, mesa: DeviceTable, response: Response
):
    conn.execute(
        "SELECT 1 FROM cafe_table WHERE number = %s FOR UPDATE", (mesa,)
    ).fetchone()
    if corpo.client_key is not None:
        existente = conn.execute(
            "SELECT id FROM customer_order "
            "WHERE table_number = %s AND client_key = %s",
            (mesa, corpo.client_key),
        ).fetchone()
        if existente is not None:
            response.status_code = 200
            return _para_cliente(buscar_pedido(conn, existente[0]))
    pendentes = conn.execute(
        "SELECT count(*) FROM customer_order "
        "WHERE table_number = %s AND status = 'pending'",
        (mesa,),
    ).fetchone()[0]
    if pendentes >= MAX_PENDENTES_POR_MESA:
        raise HTTPException(
            status_code=429,
            detail=(
                "Há demasiados pedidos a aguardar nesta mesa. "
                "Chame o empregado."
            ),
        )
    pedido = OrderIn(
        table_number=mesa,
        notes=corpo.notes,
        items=[
            OrderItemIn(
                menu_item_id=item.menu_item_id,
                quantity=item.quantity,
                notes=item.notes,
            )
            for item in corpo.items
        ],
    )
    try:
        criado = criar_pedido(pedido, conn)
    except HTTPException as erro:
        if erro.status_code == 409:
            raise HTTPException(
                status_code=409, detail="Item indisponível no momento"
            )
        raise
    if corpo.client_key is not None:
        conn.execute(
            "UPDATE customer_order SET client_key = %s WHERE id = %s",
            (corpo.client_key, criado.id),
        )
    return _para_cliente(criado)


@router.get("/device/orders", response_model=list[DeviceOrderOut])
def list_device_orders(conn: DbConn, mesa: DeviceTable):
    rows = conn.execute(
        "SELECT id FROM customer_order "
        "WHERE table_number = %s AND status NOT IN ('paid', 'cancelled') "
        "ORDER BY created_at DESC, id DESC",
        (mesa,),
    ).fetchall()
    return [_para_cliente(buscar_pedido(conn, row[0])) for row in rows]


@router.post("/device/calls", status_code=201, response_model=WaiterCallOut)
def create_device_call(corpo: WaiterCallIn, conn: DbConn, mesa: DeviceTable):
    return create_call(mesa, corpo, conn)


@router.get("/device/calls", response_model=list[WaiterCallOut])
def list_device_calls(conn: DbConn, mesa: DeviceTable):
    """Só as chamadas ainda por atender: quando uma sai daqui, o empregado já foi."""
    return [
        chamada for chamada in list_calls(conn) if chamada.table_number == mesa
    ]


@router.get("/device/bill", response_model=BillOut)
def device_bill(conn: DbConn, mesa: DeviceTable):
    row = conn.execute(
        "SELECT count(*), COALESCE(SUM(t.total), 0)::NUMERIC(10,2) "
        "FROM customer_order o "
        "JOIN v_order_total t ON t.order_id = o.id "
        "WHERE o.table_number = %s "
        "AND o.status NOT IN ('paid', 'cancelled')",
        (mesa,),
    ).fetchone()
    return BillOut(table_number=mesa, total_due=row[1], open_orders=row[0])