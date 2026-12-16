import os
import numpy as np

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pgvector.psycopg import register_vector
from conexion_db import conectar_db

# ==========================================
# CONFIGURACION VECTORIAL
# ==========================================

TAMANO_FRAGMENTO = 1000
SUPERPOSICION = 200

MODELO = os.getenv(
    "GEMINI_EMBEDDING_MODELO",
    "models/gemini-embedding-001"
)

DIMENSIONES = 768


# ==========================================
# DIVIDIR DOCUMENTOS EN FRAGMENTOS
# ==========================================

def dividir_texto(texto):
    fragmentos = []
    inicio = 0

    while inicio < len(texto):
        fin = min(inicio + TAMANO_FRAGMENTO, len(texto))

        fragmento = texto[inicio:fin].strip()

        if fragmento:
            fragmentos.append(fragmento)

        if fin == len(texto):
            break

        inicio = fin - SUPERPOSICION

    return fragmentos


# ==========================================
# GENERAR EMBEDDINGS
# ==========================================

def generar_embeddings(textos, prefijo):

    embeddings = GoogleGenerativeAIEmbeddings(
        model=MODELO,
        google_api_key=os.getenv("GOOGLE_API_KEY")
    )

    if prefijo == "search_document: ":

        resultado = embeddings.embed_documents(
            textos,
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=DIMENSIONES
        )

    elif prefijo == "search_query: ":

        resultado = [
            embeddings.embed_query(
                texto,
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=DIMENSIONES
            )
            for texto in textos
        ]

    else:
        raise ValueError("Tipo de embedding incorrecto.")

    vectores = np.asarray(
        resultado,
        dtype=np.float32
    )

    if (
        vectores.shape != (len(textos), DIMENSIONES)
        or not np.isfinite(vectores).all()
    ):
        raise ValueError("Embeddings invalidos.")

    return vectores


# ==========================================
# GUARDAR FRAGMENTOS EN SUPABASE
# ==========================================

def guardar_fragmentos(conexion, archivo_id, usuario, texto):
    fragmentos = dividir_texto(texto)

    register_vector(conexion)

    for inicio in range(0, len(fragmentos), 16):
        lote = fragmentos[inicio:inicio + 16]

        vectores = generar_embeddings(
            lote, "search_document: "
        )

        with conexion.cursor() as cursor:
            cursor.executemany("""
                INSERT INTO public.fragmentos_documentos
                (
                    archivo_id,
                    usuario,
                    numero_fragmento,
                    contenido,
                    embedding
                )
                VALUES (%s, %s, %s, %s, %s)
            """, [
                (
                    archivo_id,
                    usuario,
                    inicio + i + 1,
                    texto,
                    vector
                )
                for i, (texto, vector)
                in enumerate(zip(lote, vectores))
            ])

    return len(fragmentos)


# ==========================================
# BUSQUEDA SEMANTICA
# ==========================================

def buscar_fragmentos(
    conexion, usuario, pregunta, archivo_id=None
):
    filtro = """
        FROM public.fragmentos_documentos f
        JOIN public.archivos_estudiantes a
        ON a.id = f.archivo_id
        WHERE f.usuario = %s AND a.usuario = %s
    """

    parametros = [usuario, usuario]

    if archivo_id is not None:
        filtro += " AND f.archivo_id = %s"
        parametros.append(archivo_id)

    if conexion.execute(
        "SELECT 1" + filtro + " LIMIT 1",
        parametros
    ).fetchone() is None:
        return []

    register_vector(conexion)

    vector = generar_embeddings(
        [pregunta], "search_query: "
    )[0]

    return conexion.execute("""
        SELECT
            a.nombre_original,
            f.numero_fragmento,
            f.contenido,
            1 - (f.embedding <=> %s) AS similitud
    """ + filtro + """
        ORDER BY f.embedding <=> %s
        LIMIT 3
    """, [
        vector,
        *parametros,
        vector
    ]).fetchall()


# ==========================================
# PRUEBAS DE CONEXION VECTORIAL
# ==========================================

if __name__ == "__main__":

    with conectar_db() as conexion:
        register_vector(conexion)

        print("Conexion vectorial a Supabase correcta.")

        version = conexion.execute("""
            SELECT extversion
            FROM pg_extension
            WHERE extname = 'vector'
        """).fetchone()

        print("Version PgVector:", version[0])

    texto = "A" * 2500
    fragmentos = dividir_texto(texto)

    print("\n===== PRUEBA DE CHUNKING =====")
    print("Caracteres originales:", len(texto))
    print("Fragmentos generados:", len(fragmentos))

    for i, fragmento in enumerate(fragmentos):
        print(
            f"Fragmento {i + 1}:",
            len(fragmento),
            "caracteres"
        )

    print("\n===== PRUEBA DE EMBEDDINGS =====")

    vectores = generar_embeddings(
        ["La ingenieria de software utiliza metodologias agiles."],
        "search_document: "
    )

    print("Embeddings generados:", len(vectores))
    print("Dimensiones:", vectores.shape[1])

    print("\n===== PRUEBA DE EMBEDDING DE CONSULTA =====")

    vector_consulta = generar_embeddings(
        ["Que son las metodologias agiles?"],
        "search_query: "
    )

    print("Embeddings generados:", len(vector_consulta))
    print("Dimensiones:", vector_consulta.shape[1])

    print("Prueba finalizada correctamente.")