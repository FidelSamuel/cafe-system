from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StringConstraints

from app.auth import AdminUser, require_admin
from app.db import DbConn
from app.login_guard import limpar_falhas, normalizar_email
from app.security import hash_password

router = APIRouter(dependencies=[Depends(require_admin)])


Nome = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


class UserIn(BaseModel):
    name: Nome | None = None
    email: str = Field(
        min_length=3,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    password: str = Field(min_length=12, max_length=128)
    role: Literal["admin", "staff"]


class UserEdit(BaseModel):
    name: Nome
    role: Literal["admin", "staff"]


class UserOut(BaseModel):
    id: int
    name: str | None
    email: str
    role: str
    active: bool


_COLUNAS = "id, name, email, role, active"


def _montar(row) -> UserOut:
    if row is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    return UserOut(id=row[0], name=row[1], email=row[2], role=row[3], active=row[4])


def create_user(
    conn, email: str, password: str, role: str, name: str | None = None
) -> UserOut:
    row = conn.execute(
        "INSERT INTO app_user (name, email, password_hash, role) "
        f"VALUES (%s, lower(%s), %s, %s) RETURNING {_COLUNAS}",
        (name, email.strip(), hash_password(password), role),
    ).fetchone()
    return _montar(row)


@router.post("/users", status_code=201, response_model=UserOut)
def create(corpo: UserIn, conn: DbConn):
    try:
        return create_user(
            conn, corpo.email, corpo.password, corpo.role, corpo.name
        )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409, detail="Já existe uma conta com esse e-mail"
        )


@router.get("/users", response_model=list[UserOut])
def list_users(conn: DbConn):
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM app_user ORDER BY id"
    ).fetchall()
    return [_montar(r) for r in rows]


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, corpo: UserEdit, conn: DbConn, admin: AdminUser):
    # Sem isto, a única pessoa que gere o café podia ficar trancada do lado de fora.
    if user_id == admin.id and corpo.role != "admin":
        raise HTTPException(
            status_code=409, detail="Não pode mudar a sua própria função"
        )
    row = conn.execute(
        "UPDATE app_user SET name = %s, role = %s WHERE id = %s "
        f"RETURNING {_COLUNAS}",
        (corpo.name, corpo.role, user_id),
    ).fetchone()
    return _montar(row)


@router.post("/users/{user_id}/activate", response_model=UserOut)
def activate(user_id: int, conn: DbConn):
    row = conn.execute(
        f"UPDATE app_user SET active = TRUE WHERE id = %s RETURNING {_COLUNAS}",
        (user_id,),
    ).fetchone()
    return _montar(row)


@router.post("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate(user_id: int, conn: DbConn, admin: AdminUser):
    if user_id == admin.id:
        raise HTTPException(
            status_code=409, detail="Não pode desativar a própria conta"
        )
    row = conn.execute(
        "UPDATE app_user SET active = FALSE WHERE id = %s "
        f"RETURNING {_COLUNAS}",
        (user_id,),
    ).fetchone()
    conta = _montar(row)
    conn.execute("DELETE FROM auth_session WHERE user_id = %s", (user_id,))
    return conta


class ResetPasswordIn(BaseModel):
    new_password: str = Field(min_length=12, max_length=128)


@router.post("/users/{user_id}/reset-password", status_code=204)
def reset_password(
    user_id: int, corpo: ResetPasswordIn, conn: DbConn, admin: AdminUser
):
    if user_id == admin.id:
        raise HTTPException(
            status_code=409,
            detail="Use a troca de senha da própria conta",
        )
    row = conn.execute(
        "UPDATE app_user SET password_hash = %s WHERE id = %s "
        "RETURNING email",
        (hash_password(corpo.new_password), user_id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    conn.execute("DELETE FROM auth_session WHERE user_id = %s", (user_id,))
    limpar_falhas(conn, normalizar_email(row[0]))
    return Response(status_code=204)