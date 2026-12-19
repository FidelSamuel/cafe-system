import getpass
import sys

import psycopg

from app.db import get_connection
from app.users import create_user


def main() -> int:
    if len(sys.argv) != 2:
        print("Uso: python -m app.create_admin email@cafe.pt")
        return 2
    email = sys.argv[1].strip()
    password = getpass.getpass("Senha do administrador: ")
    if not 12 <= len(password) <= 128:
        print("A senha precisa ter entre 12 e 128 caracteres.")
        return 2
    confirmacao = getpass.getpass("Repita a senha: ")
    if password != confirmacao:
        print("As senhas não coincidem.")
        return 2
    conn = get_connection()
    try:
        user = create_user(conn, email, password, "admin")
        conn.commit()
    except psycopg.errors.UniqueViolation:
        conn.rollback()
        print("Já existe uma conta com esse e-mail.")
        return 1
    finally:
        conn.close()
    print(f"Administrador criado: {user.email} (id {user.id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
