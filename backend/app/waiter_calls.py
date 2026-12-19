from datetime import datetime
from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field  # MUDOU: entrou o Field

from app.db import DbConn
from app.auth import require_staff

router = APIRouter(dependencies=[Depends(require_staff)])

CallKind = Literal["assist", "bill"]
CallStatus = Literal["pending", "attended"]


class WaiterCallIn(BaseModel):
    kind: CallKind = "assist"
    note: str | None = Field(default=None, max_length=200)  # MUDOU: limite de 200


class WaiterCallOut(BaseModel):
    id: int
    table_number: int
    kind: str
    status: str
    note: str | None = None
    created_at: datetime
    attended_at: datetime | None = None


_COLUNAS = "id, table_number, kind, status, note, created_at, attended_at"


def _montar_chamada(row) -> WaiterCallOut:
    return WaiterCallOut(
        id=row[0],
        table_number=row[1],
        kind=row[2],
        status=row[3],
        note=row[4],
        created_at=row[5],
        attended_at=row[6],
    )


@router.post(
    "/tables/{number}/calls", status_code=201, response_model=WaiterCallOut
)
def create_call(number: int, call: WaiterCallIn, conn: DbConn):
    mesa = conn.execute(
        "SELECT 1 FROM cafe_table WHERE number = %s AND active", (number,)  # MUDOU: AND active
    ).fetchone()
    if mesa is None:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")
    try:
        row = conn.execute(
            f"INSERT INTO waiter_call (table_number, kind, note) "
            f"VALUES (%s, %s, %s) RETURNING {_COLUNAS}",
            (number, call.kind, call.note),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Já existe uma chamada pendente desta mesa para este tipo",
        )
    return _montar_chamada(row)


@router.get("/calls", response_model=list[WaiterCallOut])
def list_calls(conn: DbConn, status: CallStatus = "pending"):
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM waiter_call WHERE status = %s "
        f"ORDER BY created_at, id",
        (status,),
    ).fetchall()
    return [_montar_chamada(r) for r in rows]


@router.post("/calls/{call_id}/attend", response_model=WaiterCallOut)
def attend_call(call_id: int, conn: DbConn):
    row = conn.execute(
        "SELECT status FROM waiter_call WHERE id = %s FOR UPDATE",
        (call_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Chamada não encontrada")
    if row[0] == "attended":
        raise HTTPException(
            status_code=409, detail="A chamada já foi atendida"
        )
    row = conn.execute(
        f"UPDATE waiter_call SET status = 'attended', attended_at = now() "
        f"WHERE id = %s RETURNING {_COLUNAS}",
        (call_id,),
    ).fetchone()
    return _montar_chamada(row)