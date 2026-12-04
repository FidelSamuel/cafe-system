import psycopg

from app.config import get_db_settings


def get_connection():
    return psycopg.connect(**get_db_settings(), connect_timeout=3)