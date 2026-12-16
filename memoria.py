
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver

from conexion_db import conectar_db


def inicializar_memoria():

    with conectar_db(autocommit=True) as conexion:

        conexion.row_factory = dict_row

        memoria = PostgresSaver(conexion)

        memoria.setup()

        print("Memoria persistente inicializada correctamente.")


if __name__ == "__main__":

    print("\n===== MEMORIA PERSISTENTE =====")

    inicializar_memoria()
