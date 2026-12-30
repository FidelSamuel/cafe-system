import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StrictBool

from app.db import DbConn
from app.auth import require_admin, require_staff

router = APIRouter()


class TableIn(BaseModel):
    number: int = Field(gt=0, le=9999)


class TableActiveIn(BaseModel):
    active: StrictBool


class TableOut(BaseModel):
    number: int
    active: bool


class TableDeviceOut(TableOut):
    has_tablet: bool


@router.post(
    "/tables",
    status_code=201,
    response_model=TableOut,
    dependencies=[Depends(require_admin)],
)
def create_table(table: TableIn, conn: DbConn):
    try:
        row = conn.execute(
            "INSERT INTO cafe_table (number) VALUES (%s) "
            "RETURNING number, active",
            (table.number,),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409, detail="Já existe uma mesa com esse número"
        )
    return TableOut(number=row[0], active=row[1])


@router.get(
    "/tables",
    response_model=list[TableOut],
    dependencies=[Depends(require_staff)],
)
def list_tables(conn: DbConn):
    rows = conn.execute(
        "SELECT number, active FROM cafe_table ORDER BY number"
    ).fetchall()
    return [TableOut(number=r[0], active=r[1]) for r in rows]


@router.get(
    "/tables/devices",
    response_model=list[TableDeviceOut],
    dependencies=[Depends(require_admin)],
)
def list_table_devices(conn: DbConn):
    """As mesas e se têm um tablet ligado. O código em si nunca se mostra outra vez."""
    rows = conn.execute(
        "SELECT number, active, device_token_hash IS NOT NULL "
        "FROM cafe_table ORDER BY number"
    ).fetchall()
    return [TableDeviceOut(number=r[0], active=r[1], has_tablet=r[2]) for r in rows]


@router.put(
    "/tables/{number}/active",
    response_model=TableOut,
    dependencies=[Depends(require_admin)],
)
def set_table_active(number: int, corpo: TableActiveIn, conn: DbConn):
    """Retirar uma mesa não a apaga: os pedidos antigos continuam a apontar para ela."""
    # Travada, para não entrar um pedido entre a pergunta e a mudança.
    mesa = conn.execute(
        "SELECT 1 FROM cafe_table WHERE number = %s FOR UPDATE", (number,)
    ).fetchone()
    if mesa is None:
        raise HTTPException(status_code=404, detail="Mesa não encontrada")
    if not corpo.active:
        aberta = conn.execute(
            "SELECT EXISTS (SELECT 1 FROM customer_order WHERE table_number = %s "
            "AND status NOT IN ('paid', 'cancelled'))",
            (number,),
        ).fetchone()[0]
        if aberta:
            raise HTTPException(
                status_code=409, detail="Esta mesa ainda tem uma conta por pagar"
            )
        # O tablet dela deixa de entrar, e não volta a entrar sozinho se for reposta.
        conn.execute(
            "UPDATE cafe_table SET device_token_hash = NULL WHERE number = %s", (number,)
        )
    row = conn.execute(
        "UPDATE cafe_table SET active = %s WHERE number = %s RETURNING number, active",
        (corpo.active, number),
    ).fetchone()
    return TableOut(number=row[0], active=row[1])
