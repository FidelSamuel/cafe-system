from datetime import date, time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, StringConstraints

from app.auth import require_admin
from app.db import DbConn
from app.photos import EnderecoDaFoto, conferir_foto
from app.translation import Agendar, ler_textos, marcar_automaticas

router = APIRouter()

Titulo = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
TituloOpcional = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]
Descricao = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, max_length=1000),
]
_COLUNAS = (
    "id, title_pt, title_en, title_es, "
    "description_pt, description_en, description_es, "
    "event_date, event_time, image_url"
)


class EventIn(BaseModel):
    title_pt: Titulo
    title_en: TituloOpcional = None
    title_es: TituloOpcional = None
    description_pt: Descricao = None
    description_en: Descricao = None
    description_es: Descricao = None
    event_date: date
    event_time: time | None = None
    image_url: EnderecoDaFoto = None
    published: bool = True


class EventPublicOut(BaseModel):
    id: int
    title_pt: str
    title_en: str | None = None
    title_es: str | None = None
    description_pt: str | None = None
    description_en: str | None = None
    description_es: str | None = None
    event_date: date
    event_time: time | None = None
    image_url: str | None = None


class EventAdminOut(EventPublicOut):
    published: bool
    auto_translated: list[str] = []


def _publico(row) -> EventPublicOut:
    return EventPublicOut(
        id=row[0],
        title_pt=row[1],
        title_en=row[2],
        title_es=row[3],
        description_pt=row[4],
        description_en=row[5],
        description_es=row[6],
        event_date=row[7],
        event_time=row[8],
        image_url=row[9],
    )


def _admin(row) -> EventAdminOut:
    return EventAdminOut(
        **_publico(row).model_dump(), published=row[10], auto_translated=row[11]
    )


@router.get("/public/events", response_model=list[EventPublicOut])
def list_public_events(
    conn: DbConn, range: Literal["week", "month"] = "week"
):
    dias = 6 if range == "week" else 29
    rows = conn.execute(
        f"SELECT {_COLUNAS} FROM event "
        "WHERE published "
        "AND event_date >= (now() AT TIME ZONE 'Europe/Lisbon')::date "
        "AND event_date <= (now() AT TIME ZONE 'Europe/Lisbon')::date + %s "
        "ORDER BY event_date, event_time NULLS LAST, id",
        (dias,),
    ).fetchall()
    return [_publico(row) for row in rows]


@router.get(
    "/events",
    response_model=list[EventAdminOut],
    dependencies=[Depends(require_admin)],
)
def list_events(conn: DbConn):
    rows = conn.execute(
        f"SELECT {_COLUNAS}, published, auto_translated FROM event "
        "ORDER BY event_date, event_time NULLS LAST, id"
    ).fetchall()
    return [_admin(row) for row in rows]


@router.post(
    "/events",
    status_code=201,
    response_model=EventAdminOut,
    dependencies=[Depends(require_admin)],
)
def create_event(corpo: EventIn, conn: DbConn, _: Agendar):
    conferir_foto(conn, corpo.image_url)
    row = conn.execute(
        "INSERT INTO event (title_pt, title_en, title_es, "
        "description_pt, description_en, description_es, "
        "event_date, event_time, image_url, published) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
        f"RETURNING {_COLUNAS}, published, auto_translated",
        (
            corpo.title_pt,
            corpo.title_en,
            corpo.title_es,
            corpo.description_pt,
            corpo.description_en,
            corpo.description_es,
            corpo.event_date,
            corpo.event_time,
            corpo.image_url,
            corpo.published,
        ),
    ).fetchone()
    return _admin(row)


@router.put(
    "/events/{event_id}",
    response_model=EventAdminOut,
    dependencies=[Depends(require_admin)],
)
def update_event(event_id: int, corpo: EventIn, conn: DbConn, _: Agendar):
    conferir_foto(conn, corpo.image_url)
    antes = ler_textos(conn, "event", event_id)
    row = conn.execute(
        "UPDATE event SET title_pt = %s, title_en = %s, title_es = %s, "
        "description_pt = %s, description_en = %s, description_es = %s, "
        "event_date = %s, event_time = %s, image_url = %s, published = %s "
        f"WHERE id = %s RETURNING id",
        (
            corpo.title_pt,
            corpo.title_en,
            corpo.title_es,
            corpo.description_pt,
            corpo.description_en,
            corpo.description_es,
            corpo.event_date,
            corpo.event_time,
            corpo.image_url,
            corpo.published,
            event_id,
        ),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    marcar_automaticas(conn, "event", event_id, antes)
    row = conn.execute(
        f"SELECT {_COLUNAS}, published, auto_translated FROM event WHERE id = %s",
        (event_id,),
    ).fetchone()
    return _admin(row)


@router.delete(
    "/events/{event_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
)
def delete_event(event_id: int, conn: DbConn):
    row = conn.execute(
        "DELETE FROM event WHERE id = %s RETURNING id", (event_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return Response(status_code=204)