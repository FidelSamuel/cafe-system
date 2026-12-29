"""Painel: enviar a foto de um item. O ficheiro recebido nunca é de confiança."""
import io
import struct
import zlib

import pytest
from PIL import Image

from app import photos


def ficheiro(formato="JPEG", tamanho=(800, 600), cor="brown", modo="RGB", **opcoes):
    saida = io.BytesIO()
    Image.new(modo, tamanho, cor).save(saida, formato, **opcoes)
    return saida.getvalue()


def enviar(api, conteudo, tipo="image/jpeg", **kw):
    return api.post("/photos", content=conteudo, headers={"Content-Type": tipo} | kw.pop("headers", {}))


def abrir(api, endereco):
    r = api.get(endereco)
    assert r.status_code == 200, r.text
    return r, Image.open(io.BytesIO(r.content))


@pytest.mark.parametrize("formato", ["JPEG", "PNG", "WEBP"])
def test_enviar_e_ver(api, formato):
    r = enviar(api, ficheiro(formato))
    assert r.status_code == 201, r.text
    resposta, imagem = abrir(api, r.json()["image_url"])
    assert imagem.format == "WEBP"
    assert imagem.size == (800, 600)
    assert resposta.headers["content-type"] == "image/webp"
    assert resposta.headers["x-content-type-options"] == "nosniff"
    assert "immutable" in resposta.headers["cache-control"]


def test_qualquer_pessoa_ve_a_foto(anon_api, login_as):
    r = enviar(anon_api, ficheiro(), headers=login_as("admin"))
    assert anon_api.get(r.json()["image_url"]).status_code == 200


def test_foto_grande_e_reduzida_sem_deformar(api):
    _, imagem = abrir(api, enviar(api, ficheiro(tamanho=(4000, 3000))).json()["image_url"])
    assert imagem.size == (1200, 900)


def test_foto_deitada_do_celular_fica_direita(api):
    exif = Image.Exif()
    exif[0x0112] = 6  # "rodar 90 graus para mostrar"
    _, imagem = abrir(
        api, enviar(api, ficheiro(tamanho=(800, 600), exif=exif)).json()["image_url"]
    )
    assert imagem.size == (600, 800)


def test_a_localizacao_do_celular_nao_e_guardada(api):
    exif = Image.Exif()
    exif.get_ifd(0x8825)[1] = "N"
    exif[0x010F] = "MarcaDoCelular"
    original = ficheiro(exif=exif)
    assert b"MarcaDoCelular" in original
    resposta, imagem = abrir(api, enviar(api, original).json()["image_url"])
    assert b"MarcaDoCelular" not in resposta.content
    assert len(imagem.getexif()) == 0


def test_fundo_transparente_fica_branco(api):
    _, imagem = abrir(
        api, enviar(api, ficheiro("PNG", modo="RGBA", cor=(0, 0, 0, 0))).json()["image_url"]
    )
    assert min(imagem.convert("RGB").getpixel((10, 10))) > 250


def test_a_mesma_foto_so_se_guarda_uma_vez(api, conn):
    a, b = enviar(api, ficheiro()).json(), enviar(api, ficheiro()).json()
    assert a == b
    assert conn.execute("SELECT count(*) FROM photo").fetchone()[0] == 1


def _png_gigante():
    """Um PNG de poucos bytes que diz ter 60 000 x 60 000 pontos."""
    def bloco(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados))

    cabecalho = struct.pack(">IIBBBBB", 60000, 60000, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", cabecalho)
        + bloco(b"IDAT", zlib.compress(b"\0" * 100)) + bloco(b"IEND", b"")
    )


@pytest.mark.parametrize(
    "conteudo",
    [
        b"",
        b"isto nao e uma foto",
        b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>",
        ficheiro("GIF"),
        ficheiro()[:400],
        ficheiro("PNG")[:200],
        _png_gigante(),
    ],
    ids=["vazio", "texto", "svg com script", "gif", "jpeg cortado", "png cortado", "png gigante"],
)
def test_ficheiros_maus_dao_422_e_nada_se_guarda(api, conn, conteudo):
    # O tipo declarado não conta: qualquer pessoa pode escrever "image/jpeg".
    assert enviar(api, conteudo).status_code == 422
    assert conn.execute("SELECT count(*) FROM photo").fetchone()[0] == 0


def test_ficheiro_grande_demais_da_413(api, monkeypatch):
    monkeypatch.setattr(photos, "MAX_BYTES", 1000)
    assert enviar(api, b"x" * 1001).status_code == 413


def test_sem_permissao_nem_chega_a_ler_o_ficheiro(anon_api, login_as, monkeypatch):
    monkeypatch.setattr(photos, "MAX_BYTES", 10)
    assert enviar(anon_api, b"x" * 50).status_code == 401
    assert enviar(anon_api, b"x" * 50, headers=login_as("staff")).status_code == 403


@pytest.mark.parametrize("nome", ["a" * 64, "curto", "A" * 64, "..%2Fsegredo"])
def test_foto_que_nao_existe(api, nome):
    assert api.get(f"/photos/{nome}.webp").status_code in (404, 422)


def test_usar_a_foto_num_item_e_num_evento(api):
    endereco = enviar(api, ficheiro()).json()["image_url"]
    item = api.post("/menu-items", json={"name_pt": "Com foto", "price": "1", "image_url": endereco})
    assert item.status_code == 201, item.text
    assert item.json()["image_url"] == endereco
    publico = next(i for i in api.get("/public/menu").json() if i["id"] == item.json()["id"])
    assert publico["image_url"] == endereco
    evento = api.post(
        "/events", json={"title_pt": "Festa", "event_date": "2027-01-10", "image_url": endereco}
    )
    assert evento.status_code == 201, evento.text
    assert evento.json()["image_url"] == endereco


def test_evento_com_foto_inexistente_da_422(api):
    r = api.post(
        "/events",
        json={"title_pt": "Festa", "event_date": "2027-01-10", "image_url": f"/photos/{'a' * 64}.webp"},
    )
    assert r.status_code == 422


def test_fotos_antigas_que_ninguem_usa_sao_apagadas(api, conn):
    no_item = enviar(api, ficheiro(cor="red")).json()["image_url"]
    no_evento = enviar(api, ficheiro(cor="blue")).json()["image_url"]
    abandonada = enviar(api, ficheiro(cor="green")).json()["image_url"]
    api.post("/menu-items", json={"name_pt": "X", "price": "1", "image_url": no_item})
    api.post("/events", json={"title_pt": "Y", "event_date": "2027-01-10", "image_url": no_evento})
    conn.execute("UPDATE photo SET created_at = now() - interval '25 hours'")
    recente = enviar(api, ficheiro(cor="yellow")).json()["image_url"]
    estados = {e: api.get(e).status_code for e in (no_item, no_evento, abandonada, recente)}
    assert estados == {no_item: 200, no_evento: 200, abandonada: 404, recente: 200}
