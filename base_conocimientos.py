
import sqlite3
import re
import unicodedata
from pathlib import Path

# ==========================================
# RUTAS DEL PROYECTO
# ==========================================

CARPETA = Path(__file__).parent
ARCHIVO = CARPETA / "conocimientos" / "ingenieria_software.txt"
BASE_DATOS = CARPETA / "conocimientos.db"

# Palabras comunes que no aportan mucho a la búsqueda
PALABRAS_COMUNES = {
    "para", "como", "cual", "cuales", "cuando",
    "donde", "porque", "sobre", "entre", "explica",
    "explicame", "quiero", "puedes", "dame",
    "ejemplo", "ejemplos", "hacer", "tiene",
    "tienen", "son", "una", "uno", "unos",
    "unas", "los", "las", "del", "con",
    "que", "por", "sus", "software",
    "ingenieria"
}


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):
    texto = texto.lower()

    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return texto


def obtener_palabras(texto):
    texto = normalizar(texto)

    palabras = re.findall(r"[a-z0-9]+", texto)

    return {
        palabra for palabra in palabras
        if len(palabra) >= 3
        and palabra not in PALABRAS_COMUNES
    }


# ==========================================
# CREAR BASE DE DATOS
# ==========================================

def crear_base():
    with sqlite3.connect(BASE_DATOS) as conexion:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS conocimientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tema TEXT UNIQUE NOT NULL,
                contenido TEXT NOT NULL
            )
        """)


# ==========================================
# CARGAR CONOCIMIENTOS
# ==========================================

def cargar_conocimientos():
    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontro el archivo: {ARCHIVO}"
        )

    crear_base()

    texto = ARCHIVO.read_text(encoding="utf-8")

    # Cada tema comienza con "TEMA:"
    secciones = re.split(
        r"(?=^TEMA:\s*)",
        texto,
        flags=re.MULTILINE
    )

    registros = []

    for seccion in secciones:
        seccion = seccion.strip()

        if not seccion.startswith("TEMA:"):
            continue

        lineas = seccion.splitlines()
        tema = lineas[0].replace("TEMA:", "", 1).strip()

        if tema:
            registros.append((tema, seccion))

    if not registros:
        raise ValueError(
            "No se encontraron temas con el formato TEMA:"
        )

    with sqlite3.connect(BASE_DATOS) as conexion:
        # Sustituye los conocimientos anteriores.
        # No modifica la base de sesiones ni usuarios.
        conexion.execute("DELETE FROM conocimientos")

        conexion.executemany(
            """
            INSERT INTO conocimientos (tema, contenido)
            VALUES (?, ?)
            """,
            registros
        )

    print(
        f"Base de conocimientos actualizada: "
        f"{len(registros)} temas de Ingenieria de Software."
    )


# ==========================================
# CONSULTAR CONOCIMIENTOS
# ==========================================

def consultar_conocimientos(pregunta: str) -> str:
    """Recupera los temas mas relacionados con la pregunta."""

    crear_base()

    palabras_pregunta = obtener_palabras(pregunta)

    if not palabras_pregunta:
        return "No se encontro informacion relacionada en la base de conocimientos."

    with sqlite3.connect(BASE_DATOS) as conexion:
        registros = conexion.execute(
            "SELECT tema, contenido FROM conocimientos"
        ).fetchall()

    resultados = []

    for tema, contenido in registros:
        palabras_tema = obtener_palabras(tema)
        palabras_contenido = obtener_palabras(contenido)

        coincidencias_tema = len(
            palabras_pregunta & palabras_tema
        )

        coincidencias_contenido = len(
            palabras_pregunta & palabras_contenido
        )

        # Las coincidencias con el titulo tienen mas peso
        puntuacion = (
            coincidencias_tema * 5
            + coincidencias_contenido
        )

        if puntuacion > 0:
            resultados.append(
                (puntuacion, tema, contenido)
            )

    resultados.sort(
        key=lambda resultado: resultado[0],
        reverse=True
    )

    if not resultados:
        return "No se encontro informacion relacionada en la base de conocimientos."

    # Devuelve hasta tres temas relevantes
    return "\n\n".join(
        contenido
        for _, _, contenido in resultados[:3]
    )


# ==========================================
# EJECUCION Y PRUEBAS
# ==========================================

if __name__ == "__main__":
    cargar_conocimientos()

    preguntas = [
        "Que es Scrum",
        "Explicame los requisitos funcionales",
        "Que es un diagrama de clases",
        "Como se realizan las pruebas de software"
    ]

    for pregunta in preguntas:
        print("\n" + "=" * 50)
        print("PREGUNTA:", pregunta)
        print(consultar_conocimientos(pregunta))
