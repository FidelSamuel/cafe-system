import hashlib
import io
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, StringConstraints

from app.auth import require_admin
from app.db import DbConn

router = APIRouter()

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 50_000_000
MAX_LADO = 1200
FORMATOS = ("JPEG", "PNG", "WEBP")

# Fotos enviadas pelo painel, as da pasta do site ou um endereço externo.
EnderecoDaFoto = Annotated[
    str | None,
    StringConstraints(
        max_length=500,
        pattern=r"^(https?://\S+|/photos/[0-9a-f]{64}\.webp|/fotos/[\w-]+\.\w+)$",
    ),
]


class PhotoOut(BaseModel):
    image_url: str


async def ler_corpo(request: Request) -> bytes:
    """Lê o ficheiro aos bocados e desiste assim que passa do limite."""
    partes = []
    lidos = 0
    async for parte in request.stream():
        lidos += len(parte)
        if lidos > MAX_BYTES:
            raise HTTPException(
                status_code=413, detail="A foto é grande demais. O máximo são 10 MB."
            )
        partes.append(parte)
    return b"".join(partes)


def preparar_foto(original: bytes) -> bytes:
    """Confirma que é mesmo uma imagem e devolve uma cópia nova, em WebP.

    Nunca se guarda o ficheiro recebido: a cópia só leva os pontos da imagem. Fica
    leve e perde o que vinha escondido (a localização do celular, por exemplo).
    """
    try:
        with Image.open(io.BytesIO(original), formats=FORMATOS) as imagem:
            # Vê o tamanho antes de abrir os pontos: um ficheiro pequeno pode
            # esconder uma imagem gigante, feita para esgotar a memória.
            if imagem.width * imagem.height > MAX_PIXELS:
                raise HTTPException(
                    status_code=422, detail="A foto tem dimensões grandes demais"
                )
            # Os celulares guardam a foto deitada e uma nota a dizer para a rodar.
            imagem = ImageOps.exif_transpose(imagem)
            imagem.thumbnail((MAX_LADO, MAX_LADO))
            imagem = imagem.convert("RGBA")
            fundo = Image.new("RGBA", imagem.size, "white")
            fundo.alpha_composite(imagem)
            saida = io.BytesIO()
            fundo.convert("RGB").save(saida, "WEBP", quality=82)
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        SyntaxError,
        ValueError,
    ):
        raise HTTPException(
            status_code=422,
            detail="Não foi possível ler a foto. Use um ficheiro JPG, PNG ou WebP.",
        )
    return saida.getvalue()


def conferir_foto(conn, image_url: str | None) -> None:
    """Uma foto do painel tem de existir quando se guarda o item ou o evento."""
    if image_url is None or not image_url.startswith("/photos/"):
        return
    photo_id = image_url.removeprefix("/photos/").removesuffix(".webp")
    existe = conn.execute(
        "SELECT 1 FROM photo WHERE id = %s FOR KEY SHARE", (photo_id,)
    ).fetchone()
    if existe is None:
        raise HTTPException(
            status_code=422, detail="A foto já não existe. Envie-a outra vez."
        )


@router.post(
    "/photos",
    status_code=201,
    response_model=PhotoOut,
    dependencies=[Depends(require_admin)],
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"image/*": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
def create_photo(conn: DbConn, original: Annotated[bytes, Depends(ler_corpo)]):
    foto = preparar_foto(original)
    photo_id = hashlib.sha256(foto).hexdigest()
    conn.execute(
        "INSERT INTO photo (id, content) VALUES (%s, %s) "
        "ON CONFLICT (id) DO UPDATE SET created_at = now()",
        (photo_id, foto),
    )
    # Limpeza: fotos enviadas há mais de um dia que ninguém chegou a usar.
    conn.execute(
        "DELETE FROM photo p WHERE p.created_at < now() - interval '1 day' "
        "AND NOT EXISTS (SELECT 1 FROM menu_item m "
        "                WHERE m.image_url = '/photos/' || p.id || '.webp') "
        "AND NOT EXISTS (SELECT 1 FROM event e "
        "                WHERE e.image_url = '/photos/' || p.id || '.webp')"
    )
    return PhotoOut(image_url=f"/photos/{photo_id}.webp")


@router.get("/photos/{photo_id}.webp", response_class=Response)
def get_photo(
    photo_id: Annotated[str, Path(pattern=r"^[0-9a-f]{64}$")], conn: DbConn
):
    row = conn.execute(
        "SELECT content FROM photo WHERE id = %s", (photo_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Foto não encontrada")
    return Response(
        content=row[0],
        media_type="image/webp",
        headers={
            # O endereço muda quando a foto muda, por isso nunca fica desatualizada.
            "Cache-Control": "public, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
        },
    )
