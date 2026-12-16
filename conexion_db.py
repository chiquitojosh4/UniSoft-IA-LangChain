import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")


def conectar_db(autocommit=False):
    return psycopg.connect(
        autocommit=autocommit,
        host=os.getenv("PG_HOST"),
        port=os.getenv("PG_PORT", "5432"),
        dbname=os.getenv("PG_DATABASE"),
        user=os.getenv("PG_USER"),
        password=os.getenv("PG_PASSWORD"),
        sslmode=os.getenv("PG_SSLMODE", "require"),
        options="-c search_path=public,extensions",
        connect_timeout=10
    )


if __name__ == "__main__":
    with conectar_db() as conexion:

        resultado = conexion.execute("""
            SELECT current_database(), current_schema()
        """).fetchone()

        print("Conexion a PostgreSQL correcta.")
        print("Base de datos:", resultado[0])
        print("Esquema:", resultado[1])

        tablas = conexion.execute("""
            SELECT tablename, rowsecurity
            FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY tablename
        """).fetchall()

        print("\n===== TABLAS DISPONIBLES =====")

        for tabla, rls in tablas:
            print(f"{tabla} | RLS: {rls}")

        vector = conexion.execute("""
            SELECT extversion
            FROM pg_extension
            WHERE extname = 'vector'
        """).fetchone()

        print("\nVersion PgVector:", vector[0])