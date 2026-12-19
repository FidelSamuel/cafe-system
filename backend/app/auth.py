from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal, TypeAlias

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.db import DbConn
from app.security import hash_token, new_token, verify_password

router = APIRouter()

SESSION_HOURS = 12

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    id: int
    email: str
    role: Literal["admin", "staff"]


def _nao_autenticado(detail: str) -> HTTPException:
    return HTTPException(
        status_code=401,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    conn: DbConn,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_bearer)
    ] = None,
) -> CurrentUser:
    if credentials is None:
        raise _nao_autenticado("Não autenticado")
    row = conn.execute(
        "SELECT u.id, u.email, u.role FROM auth_session s "
        "JOIN app_user u ON u.id = s.user_id "
        "WHERE s.token_hash = %s AND s.expires_at > now() AND u.active",
        (hash_token(credentials.credentials),),
    ).fetchone()
    if row is None:
        raise _nao_autenticado("Sessão inválida ou expirada")
    return CurrentUser(id=row[0], email=row[1], role=row[2])


def require_staff(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    return user


def require_admin(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    if user.role != "admin":
        raise HTTPException(
            status_code=403, detail="Sem permissão para esta ação"
        )
    return user


AnyUser: TypeAlias = Annotated[CurrentUser, Depends(get_current_user)]
StaffUser: TypeAlias = Annotated[CurrentUser, Depends(require_staff)]
AdminUser: TypeAlias = Annotated[CurrentUser, Depends(require_admin)]


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class LoginOut(BaseModel):
    token: str
    token_type: str = "bearer"
    role: str
    expires_at: datetime


class MeOut(BaseModel):
    id: int
    email: str
    role: str


@router.post("/auth/login", response_model=LoginOut)
def login(corpo: LoginIn, conn: DbConn):
    row = conn.execute(
        "SELECT id, password_hash, role, active FROM app_user "
        "WHERE lower(email) = lower(%s)",
        (corpo.email.strip(),),
    ).fetchone()
    senha_ok = verify_password(
        corpo.password, row[1] if row is not None else None
    )
    if row is None or not row[3] or not senha_ok:
        raise _nao_autenticado("E-mail ou senha inválidos")
    token = new_token()
    expires_at = conn.execute(
        "INSERT INTO auth_session (user_id, token_hash, expires_at) "
        "VALUES (%s, %s, now() + make_interval(hours => %s)) "
        "RETURNING expires_at",
        (row[0], hash_token(token), SESSION_HOURS),
    ).fetchone()[0]
    return LoginOut(token=token, role=row[2], expires_at=expires_at)


@router.post("/auth/logout", status_code=204)
def logout(
    conn: DbConn,
    user: AnyUser,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_bearer)
    ] = None,
):
    if credentials is not None:
        conn.execute(
            "DELETE FROM auth_session WHERE token_hash = %s AND user_id = %s",
            (hash_token(credentials.credentials), user.id),
        )
    return Response(status_code=204)


@router.get("/auth/me", response_model=MeOut)
def me(user: AnyUser):
    return MeOut(id=user.id, email=user.email, role=user.role)
