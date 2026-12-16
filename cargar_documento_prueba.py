
import uuid

from pathlib import Path
from datetime import datetime

from conexion_db import conectar_db
from base_vectorial import guardar_fragmentos


usuario = "prueba_pc1"

archivo = Path(__file__).resolve().parent / "documento_prueba_rag.txt"

archivo_id = str(uuid.uuid4())

texto = archivo.read_text(encoding="utf-8")


with conectar_db() as conexion:

    with conexion.cursor() as cursor:

        cursor.execute(
            """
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
            """,
            (
                archivo_id,
                usuario,
                archivo.name,
                archivo.name,
                archivo.suffix,
                archivo.stat().st_size,
                datetime.now().isoformat()
            )
        )

    cantidad = guardar_fragmentos(
        conexion,
        archivo_id,
        usuario,
        texto
    )

    conexion.commit()


print("\n===== DOCUMENTO ALMACENADO =====")

print("Usuario:", usuario)
print("Archivo:", archivo.name)
print("ID:", archivo_id)
print("Fragmentos guardados:", cantidad)
print("Base de datos: Supabase PostgreSQL")
print("Estado: Correcto")
