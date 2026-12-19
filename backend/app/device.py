from typing import Annotated, TypeAlias

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field

from app.auth import require_admin
from app.db import DbConn
from app.orders import OrderIn, OrderItemIn, OrderOut, create_order, get_order
from app.security import hash_token, new_token
from app.waiter_calls import WaiterCallIn, WaiterCallOut, create_call

router = APIRouter()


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


@router.post("/device/orders", status_code=201, response_model=OrderOut)
def create_device_order(corpo: DeviceOrderIn, conn: DbConn, mesa: DeviceTable):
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
        return create_order(pedido, conn)
    except HTTPException as erro:
        if erro.status_code == 409:
            raise HTTPException(
                status_code=409, detail="Item indisponível no momento"
            )
        raise


@router.get("/device/orders", response_model=list[OrderOut])
def list_device_orders(conn: DbConn, mesa: DeviceTable):
    rows = conn.execute(
        "SELECT id FROM customer_order "
        "WHERE table_number = %s AND status NOT IN ('paid', 'cancelled') "
        "ORDER BY created_at DESC, id DESC",
        (mesa,),
    ).fetchall()
    return [get_order(row[0], conn) for row in rows]


@router.post("/device/calls", status_code=201, response_model=WaiterCallOut)
def create_device_call(corpo: WaiterCallIn, conn: DbConn, mesa: DeviceTable):
    return create_call(mesa, corpo, conn)