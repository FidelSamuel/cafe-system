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