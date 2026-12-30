"""Tradução automática do menu, das categorias e dos eventos.

Regras:
- guarda-se logo em português; o inglês e o espanhol chegam depois, à parte;
- o que uma pessoa escreveu nunca é mudado pela máquina;
- se o português muda, a tradução automática antiga já não serve e faz-se outra;
- os alérgenos não passam por aqui: têm nomes fixos na base de dados.
"""
import logging
from typing import Annotated, Callable

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from psycopg import sql
from pydantic import BaseModel

from app.auth import require_admin
from app.config import get_deepl_key
from app.db import DbConn, get_connection
from app.deepl import MAXIMO_POR_PEDIDO, TraducaoFalhou, traduzir

router = APIRouter(dependencies=[Depends(require_admin)])
registo = logging.getLogger(__name__)

IDIOMAS = ("en", "es")
Tradutor = Callable[[list[str], str, str], list[str]]

# tabela: (campos, que linhas interessam, contexto para o tradutor)
TABELAS = {
    "category": (
        ("name",),
        "TRUE",
        "Nome de uma secção do menu de um café em Portugal.",
    ),
    "menu_item": (
        ("name", "description"),
        "active",
        "Menu de um café em Portugal, com cafés, bebidas, doces, bolos e salgados.",
    ),
    "event": (
        ("title", "description"),
        "event_date >= (now() AT TIME ZONE 'Europe/Lisbon')::date",
        "Eventos num café em Portugal, como noites de música ao vivo.",
    ),
}

# Nomes que um tradutor estraga ("galão" também é uma medida). Fica o nome
# português, que é o que o turista vai ouvir, com uma explicação curta.
NOMES_CONHECIDOS = {
    "galão": ("Galão (tall milky coffee)", "Galão (café con mucha leche)"),
    "meia de leite": ("Meia de leite (coffee with milk)", "Café con leche"),
    "garoto": ("Garoto (small milky coffee)", "Garoto (cortado con mucha leche)"),
    "pingo": ("Pingo (espresso with a drop of milk)", "Pingo (café manchado)"),
    "bica": ("Bica (espresso)", "Bica (café solo)"),
    "abatanado": ("Abatanado (long black coffee)", "Abatanado (café largo)"),
    "imperial": ("Imperial (small draught beer)", "Imperial (caña)"),
    "fino": ("Fino (small draught beer)", "Fino (caña)"),
    "prego": ("Prego (steak sandwich)", "Prego (bocadillo de ternera)"),
    "bifana": ("Bifana (pork sandwich)", "Bifana (bocadillo de cerdo)"),
    "tosta mista": ("Ham and cheese toastie", "Sándwich mixto"),
    "pastel de nata": ("Pastel de nata (custard tart)", "Pastel de nata"),
    "bola de berlim": (
        "Bola de Berlim (Portuguese doughnut)",
        "Bola de Berlim (berlina)",
    ),
}


def _vazio(texto: str | None) -> bool:
    return not (texto or "").strip()


def ler_textos(conn, tabela: str, linha_id: int) -> dict | None:
    """O que está guardado agora. Chama-se antes de gravar, para comparar depois."""
    campos = TABELAS[tabela][0]
    colunas = [f"{c}_{i}" for c in campos for i in ("pt", *IDIOMAS)]
    row = conn.execute(
        sql.SQL("SELECT auto_translated, {} FROM {} WHERE id = %s").format(
            sql.SQL(", ").join(map(sql.Identifier, colunas)), sql.Identifier(tabela)
        ),
        (linha_id,),
    ).fetchone()
    if row is None:
        return None
    return {"auto": set(row[0]), **dict(zip(colunas, row[1:]))}


def marcar_automaticas(
    conn, tabela: str, linha_id: int, antes: dict | None = None
) -> list[str]:
    """Depois de gravar: decide que traduções continuam a ser da máquina.

    Uma tradução automática que ninguém mudou continua automática. Se mudou o
    português, apaga-se, para ser feita outra vez. Tudo o resto é de uma pessoa.
    """
    agora = ler_textos(conn, tabela, linha_id)
    automaticas = []
    apagar = []
    for campo in TABELAS[tabela][0]:
        original = f"{campo}_pt"
        for idioma in IDIOMAS:
            coluna = f"{campo}_{idioma}"
            intocada = (
                antes is not None
                and coluna in antes["auto"]
                and not _vazio(agora[coluna])
                and agora[coluna] == antes[coluna]
            )
            if not intocada:
                continue
            if agora[original] == antes[original]:
                automaticas.append(coluna)
            else:
                apagar.append(coluna)
    if apagar or set(automaticas) != agora["auto"]:
        mudancas = [sql.SQL("auto_translated = %s")]
        mudancas += [sql.SQL("{} = NULL").format(sql.Identifier(c)) for c in apagar]
        conn.execute(
            sql.SQL("UPDATE {} SET {} WHERE id = %s").format(
                sql.Identifier(tabela), sql.SQL(", ").join(mudancas)
            ),
            (automaticas, linha_id),
        )
    return automaticas


def procurar_faltas(conn) -> list[tuple[str, int, str, str, str]]:
    """Tudo o que falta traduzir: (tabela, id, campo, idioma, texto português)."""
    faltas = []
    for tabela, (campos, quais, _) in TABELAS.items():
        for campo in campos:
            for idioma in IDIOMAS:
                rows = conn.execute(
                    sql.SQL(
                        "SELECT id, {pt} FROM {tabela} WHERE {quais} "
                        "AND btrim(COALESCE({pt}, '')) <> '' "
                        "AND btrim(COALESCE({outra}, '')) = '' ORDER BY id"
                    ).format(
                        pt=sql.Identifier(f"{campo}_pt"),
                        outra=sql.Identifier(f"{campo}_{idioma}"),
                        tabela=sql.Identifier(tabela),
                        quais=sql.SQL(quais),
                    )
                ).fetchall()
                faltas += [(tabela, r[0], campo, idioma, r[1]) for r in rows]
    return faltas


def _guardar(conn, falta, texto: str) -> None:
    tabela, linha_id, campo, idioma, original = falta
    # Só escreve se continuar vazio e se o português for o mesmo: entre pedir a
    # tradução e recebê-la, alguém pode ter mudado o texto no painel.
    conn.execute(
        sql.SQL(
            "UPDATE {tabela} SET {outra} = %s, "
            "auto_translated = array_append(array_remove(auto_translated, %s), %s) "
            "WHERE id = %s AND {pt} = %s AND btrim(COALESCE({outra}, '')) = ''"
        ).format(
            tabela=sql.Identifier(tabela),
            outra=sql.Identifier(f"{campo}_{idioma}"),
            pt=sql.Identifier(f"{campo}_pt"),
        ),
        (texto, f"{campo}_{idioma}", f"{campo}_{idioma}", linha_id, original),
    )


def traduzir_faltas(conn, tradutor: Tradutor) -> int:
    """Traduz o que falta. Devolve quantos textos foram traduzidos."""
    feitos = 0
    grupos: dict[tuple[str, str], list] = {}
    for falta in procurar_faltas(conn):
        tabela, _, campo, idioma, original = falta
        conhecido = NOMES_CONHECIDOS.get(original.strip().lower())
        if tabela == "menu_item" and campo == "name" and conhecido:
            _guardar(conn, falta, conhecido[IDIOMAS.index(idioma)])
            feitos += 1
        else:
            grupos.setdefault((tabela, idioma), []).append(falta)

    for (tabela, idioma), faltas in grupos.items():
        for inicio in range(0, len(faltas), MAXIMO_POR_PEDIDO):
            lote = faltas[inicio : inicio + MAXIMO_POR_PEDIDO]
            textos = tradutor([f[4] for f in lote], idioma, TABELAS[tabela][2])
            for falta, texto in zip(lote, textos):
                if not _vazio(texto):
                    _guardar(conn, falta, texto)
                    feitos += 1
    return feitos


def _com_ligacao_propria() -> int:
    """Numa ligação à parte, em que cada tradução fica logo guardada: nada fica
    bloqueado na base de dados enquanto se espera pela resposta da internet."""
    conn = get_connection()
    try:
        conn.autocommit = True
        # Um de cada vez, para não gastar o limite a traduzir o mesmo duas vezes.
        conn.execute("SELECT pg_advisory_lock(hashtext('traducao'))")
        return traduzir_faltas(conn, traduzir)
    finally:
        conn.close()  # também liberta a vez


def traduzir_em_segundo_plano() -> None:
    try:
        _com_ligacao_propria()
    except TraducaoFalhou as erro:
        # Não se perde nada: o cliente vê em português, e tenta-se de novo ao
        # guardar outra coisa ou no botão "Traduzir agora".
        registo.warning("Tradução automática: %s", erro)


def agendar_traducao(tarefas: BackgroundTasks) -> None:
    """Corre depois de a resposta sair. Sem chave, a tradução está desligada."""
    if get_deepl_key():
        tarefas.add_task(traduzir_em_segundo_plano)


Agendar = Annotated[None, Depends(agendar_traducao)]


class TranslationStatus(BaseModel):
    enabled: bool
    missing: int


@router.get("/translations", response_model=TranslationStatus)
def translation_status(conn: DbConn):
    return TranslationStatus(
        enabled=bool(get_deepl_key()), missing=len(procurar_faltas(conn))
    )


class TranslationResult(BaseModel):
    translated: int


@router.post("/translations", response_model=TranslationResult)
def translate_missing():
    if not get_deepl_key():
        raise HTTPException(
            status_code=409, detail="A tradução automática não está ligada"
        )
    try:
        return TranslationResult(translated=_com_ligacao_propria())
    except TraducaoFalhou as erro:
        # 409 e não 5xx: o nosso sistema está bem, e o painel mostra o motivo.
        raise HTTPException(status_code=409, detail=str(erro))
