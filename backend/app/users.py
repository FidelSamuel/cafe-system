from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app.auth import AdminUser, require_admin
from app.db import DbConn
from app.login_guard import limpar_falhas, normalizar_email
from app.security import hash_password

router = APIRouter(dependencies=[Depends(require_admin)])


class UserIn(BaseModel):
    email: str = Field(
        min_length=3,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    password: str = Field(min_length=12, max_length=128)
    role: Literal["admin", "staff"]


class UserOut(BaseModel):
    id: int
    email: str
    role: str
    active: bool


def create_user(conn, email: str, password: str, role: str) -> UserOut:
    row = conn.execute(
        "INSERT INTO app_user (email, password_hash, role) "
        "VALUES (lower(%s), %s, %s) RETURNING id, email, role, active",
        (email.strip(), hash_password(password), role),
    ).fetchone()
    return UserOut(id=row[0], email=row[1], role=row[2], active=row[3])


@router.post("/users", status_code=201, response_model=UserOut)
def create(corpo: UserIn, conn: DbConn):
    try:
        return create_user(conn, corpo.email, corpo.password, corpo.role)
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409, detail="Já existe uma conta com esse e-mail"
        )


@router.get("/users", response_model=list[UserOut])
def list_users(conn: DbConn):
    rows = conn.execute(
        "SELECT id, email, role, active FROM app_user ORDER BY id"
    ).fetchall()
    return [
        UserOut(id=r[0], email=r[1], role=r[2], active=r[3]) for r in rows
    ]


@router.post("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate(user_id: int, conn: DbConn, admin: AdminUser):
    if user_id == admin.id:
        raise HTTPException(
            status_code=409, detail="Não pode desativar a própria conta"
        )
    row = conn.execute(
        "UPDATE app_user SET active = FALSE WHERE id = %s "
        "RETURNING id, email, role, active",
        (user_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    conn.execute("DELETE FROM auth_session WHERE user_id = %s", (user_id,))
    return UserOut(id=row[0], email=row[1], role=row[2], active=row[3])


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