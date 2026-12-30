"""A única parte do sistema que conhece o DeepL.

Para mudar de serviço de tradução, escreve-se outra função com a mesma forma de
traduzir() e troca-se em translation.py. O resto do código não dá por nada.
"""
import httpx

from app.config import get_deepl_key

LINGUAS = {"en": "EN-GB", "es": "ES"}
TEMPO_MAXIMO = 15
MAXIMO_POR_PEDIDO = 50  # limite do DeepL


class TraducaoFalhou(Exception):
    """O motivo vai em português, porque é mostrado no painel."""


def _endereco(chave: str) -> str:
    # As chaves do plano gratuito acabam em ":fx" e têm outro endereço.
    servidor = "api-free" if chave.endswith(":fx") else "api"
    return f"https://{servidor}.deepl.com/v2/translate"


def _motivo(estado: int) -> str:
    if estado in (401, 403):
        return "O DeepL não aceitou a chave. Confirme a DEEPL_API_KEY."
    if estado == 456:
        return "O limite de traduções do DeepL acabou."
    return "O DeepL não respondeu como devia. Tente mais tarde."


def traduzir(textos: list[str], lingua: str, contexto: str) -> list[str]:
    chave = get_deepl_key()
    try:
        resposta = httpx.post(
            _endereco(chave),
            headers={"Authorization": f"DeepL-Auth-Key {chave}"},
            json={
                "text": textos,
                "source_lang": "PT",
                "target_lang": LINGUAS[lingua],
                # Não é traduzido: só ajuda a perceber que "prego" é uma sandes.
                "context": contexto,
            },
            timeout=TEMPO_MAXIMO,
        )
    except httpx.HTTPError:
        raise TraducaoFalhou("Não foi possível chegar ao DeepL.")
    if resposta.status_code != 200:
        raise TraducaoFalhou(_motivo(resposta.status_code))
    try:
        traduzidos = [t["text"].strip() for t in resposta.json()["translations"]]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise TraducaoFalhou(_motivo(0))
    if len(traduzidos) != len(textos):
        raise TraducaoFalhou(_motivo(0))
    return traduzidos
