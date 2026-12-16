from pgvector.psycopg import register_vector
from conexion_db import conectar_db
from base_vectorial import generar_embeddings


def migrar_embeddings():

    with conectar_db() as conexion:

        register_vector(conexion)

        fragmentos = conexion.execute("""
            SELECT id, contenido
            FROM public.fragmentos_documentos
            ORDER BY id
            FOR UPDATE
        """).fetchall()

        print("Fragmentos encontrados:", len(fragmentos))

        for identificador, contenido in fragmentos:

            vector = generar_embeddings(
                [contenido],
                "search_document: "
            )[0]

            conexion.execute("""
                UPDATE public.fragmentos_documentos
                SET embedding = %s
                WHERE id = %s
            """, (vector, identificador))

            print("Fragmento actualizado:", identificador)

        conexion.commit()

        print("\nMigracion finalizada correctamente.")
        print("Total actualizado:", len(fragmentos))


if __name__ == "__main__":
    migrar_embeddings()