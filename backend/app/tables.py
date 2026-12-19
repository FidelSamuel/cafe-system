import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import DbConn
from app.auth import require_admin, require_staff

router = APIRouter()


class TableIn(BaseModel):
    number: int = Field(gt=0, le=9999)


class TableOut(BaseModel):
    number: int
    active: bool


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
