
import uuid
from datetime import datetime, timezone

from conexion_db import conectar_db
from lector_archivos import leer_archivo
from base_vectorial import guardar_fragmentos, buscar_fragmentos


def main():

    usuario = "prueba_pc1"
    otro_usuario = "usuario_inexistente_123"

    archivo_id = str(uuid.uuid4())
    nombre = "prueba_rag_supabase.txt"

    contenido = (
        "El proyecto universitario Aurora utiliza Scrum "
        "como metodologia de desarrollo. "
        "Su codigo de identificacion es UNI-2026-845. "
        "El equipo esta formado por cinco desarrolladores. "
        "Cada Sprint tiene una duracion de dos semanas."
    ).encode("utf-8")

    texto = leer_archivo(nombre, contenido)

    print("===== PRUEBA 1: LECTURA DEL DOCUMENTO =====")
    print(texto)

    try:

        print("\n===== PRUEBA 2: ALMACENAMIENTO =====")

        with conectar_db() as conexion:

            conexion.execute("""
                INSERT INTO public.archivos_estudiantes
                (
                    id,
                    usuario,
                    nombre_original,
                    nombre_guardado,
                    extension,
                    tamano,
                    fecha_subida
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                archivo_id,
                usuario,
                nombre,
                archivo_id + ".txt",
                ".txt",
                len(contenido),
                datetime.now(timezone.utc).isoformat()
            ))

            cantidad = guardar_fragmentos(
                conexion,
                archivo_id,
                usuario,
                texto
            )

        print("Documento registrado correctamente.")
        print("Fragmentos guardados:", cantidad)

        print("\n===== PRUEBA 3: PERSISTENCIA =====")

        with conectar_db() as conexion:

            resultado = conexion.execute("""
                SELECT COUNT(*)
                FROM public.fragmentos_documentos
                WHERE archivo_id = %s
            """, (archivo_id,)).fetchone()

        print("Fragmentos almacenados:", resultado[0])

        assert resultado[0] == cantidad
        assert cantidad > 0

        print("\n===== PRUEBA 4: BUSQUEDA SEMANTICA =====")

        pregunta = "Cual es el codigo del proyecto Aurora?"

        with conectar_db() as conexion:

            resultados = buscar_fragmentos(
                conexion,
                usuario,
                pregunta,
                archivo_id
            )

        assert resultados

        for fuente, numero, contenido, similitud in resultados:

            print("Fuente:", fuente)
            print("Fragmento:", numero)
            print("Contenido:", contenido)
            print("Similitud:", round(similitud, 4))

        assert any(
            "UNI-2026-845" in fila[2]
            for fila in resultados
        )

        print("\n===== PRUEBA 5: SIN ADJUNTAR DOCUMENTO =====")

        with conectar_db() as conexion:

            resultados = buscar_fragmentos(
                conexion,
                usuario,
                pregunta
            )

        assert any(
            "UNI-2026-845" in fila[2]
            for fila in resultados
        )

        print("Documento recuperado correctamente.")

        print("\n===== PRUEBA 6: AISLAMIENTO =====")

        with conectar_db() as conexion:

            resultados = buscar_fragmentos(
                conexion,
                otro_usuario,
                pregunta,
                archivo_id
            )

        print("Fragmentos obtenidos:", len(resultados))

        assert len(resultados) == 0

        print("Acceso al documento ajeno rechazado.")

        print("\nTODAS LAS PRUEBAS APROBADAS.")

    finally:

        with conectar_db() as conexion:

            conexion.execute("""
                DELETE FROM public.fragmentos_documentos
                WHERE archivo_id = %s
                AND usuario = %s
            """, (archivo_id, usuario))

            conexion.execute("""
                DELETE FROM public.archivos_estudiantes
                WHERE id = %s
                AND usuario = %s
            """, (archivo_id, usuario))

        print("\nDatos temporales de prueba eliminados.")


if __name__ == "__main__":
    main()
