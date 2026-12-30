import os

from dotenv import load_dotenv

# Lê o arquivo .env (se existir) e coloca os valores nas variáveis de ambiente.
# Não sobrescreve variáveis que já estejam definidas.
load_dotenv()


def get_db_settings() -> dict:
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME", "cafe_dev"),
        "user": os.getenv("DB_USER", "cafe_app"),
        "password": os.getenv("DB_PASSWORD", ""),
    }


def get_deepl_key() -> str:
    """Chave da tradução automática. Vazia: a tradução fica desligada."""
    return os.getenv("DEEPL_API_KEY", "").strip()


def get_cors_origins() -> list[str]:
    """Endereços de páginas que o navegador pode deixar chamar esta API.

    Vem da variável CORS_ORIGINS (endereços separados por vírgula).
    Por omissão só o servidor de desenvolvimento do React (Vite).
    Em produção define-se CORS_ORIGINS com o endereço real do site.
    """
    bruto = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )
    return [origem.strip() for origem in bruto.split(",") if origem.strip()]