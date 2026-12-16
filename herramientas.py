
from langchain.tools import tool
from ddgs import DDGS

from conexion_db import conectar_db
from base_vectorial import buscar_fragmentos
from base_conocimientos import consultar_conocimientos
from scraping import extraer_pagina

# ==========================================
# HERRAMIENTA RAG
# ==========================================

def crear_herramienta_rag(usuario, archivo_id=None):

    @tool
    def buscar_documentos(pregunta: str) -> str:
        """
        Busca informacion en los documentos del estudiante
        mediante recuperacion semantica vectorial.
        Devuelve fragmentos relevantes y sus fuentes.
        Utiliza esta herramienta para consultar documentos
        adjuntos o documentos cargados anteriormente.
        """

        print("\n===== HERRAMIENTA RAG ACTIVADA =====")

        try:
            with conectar_db() as conexion:

                resultados = buscar_fragmentos(
                    conexion,
                    usuario,
                    pregunta,
                    archivo_id
                )

            if not resultados:
                return (
                    "No se encontraron documentos "
                    "disponibles para consultar."
                )

            fuentes = []

            for fuente, numero, contenido, similitud in resultados:

                fuentes.append(
                    f"Fuente: {fuente}\n"
                    f"Fragmento: {numero}\n"
                    f"Similitud: {similitud:.4f}\n"
                    f"Contenido: {contenido}"
                )

            print("Fragmentos recuperados:", len(fuentes))

            return "\n\n".join(fuentes)

        except Exception as error:

            print("Error RAG:", type(error).__name__)

            return (
                "No se pudo consultar "
                "la base de datos vectorial."
            )

    return buscar_documentos


# ==========================================
# HERRAMIENTA DE CONOCIMIENTOS
# ==========================================

@tool
def buscar_conocimientos(pregunta: str) -> str:
    """
    Consulta la base de conocimientos especializada
    en Ingenieria de Software.
    Utiliza esta herramienta para preguntas sobre
    Scrum, Kanban, UML, requisitos, metodologias,
    calidad y pruebas de software.
    """

    print("\n===== BASE DE CONOCIMIENTOS ACTIVADA =====")

    try:

        resultado = consultar_conocimientos(pregunta)

        return resultado

    except Exception as error:

        print("Error conocimientos:", type(error).__name__)

        return (
            "No se pudo consultar "
            "la base de conocimientos."
        )


# ==========================================
# HERRAMIENTA DE BUSQUEDA WEB
# ==========================================

@tool
def buscar_web(consulta: str) -> str:
    """
    Busca informacion en internet mediante DDGS
    con seleccion automatica de motores de busqueda.
    Utiliza esta herramienta cuando se necesite
    informacion actualizada, noticias, versiones
    recientes o fuentes externas.
    Devuelve titulos, enlaces y descripciones.
    """

    print("\n===== BUSQUEDA WEB ACTIVADA =====")

    consulta = consulta.strip()

    if not consulta:
        return "La consulta esta vacia."

    for motor in ("auto", "bing", "duckduckgo"):

        try:

            print("Motor de busqueda:", motor)

            resultados = DDGS(timeout=20).text(
                consulta[:300],
                max_results=3,
                backend=motor
            )

            fuentes = []

            for resultado in resultados:

                titulo = resultado.get("title", "")

                enlace = (
                    resultado.get("href")
                    or resultado.get("url")
                    or ""
                )

                descripcion = resultado.get("body", "")

                if not enlace.startswith(
                    ("https://", "http://")
                ):
                    continue

                fuentes.append(
                    f"Titulo: {titulo}\n"
                    f"Enlace: {enlace}\n"
                    f"Descripcion: {descripcion[:900]}"
                )

            if fuentes:

                print("Busqueda completada:", motor)

                return "\n\n".join(fuentes)

        except Exception as error:

            print(
                "Error de busqueda:",
                motor,
                type(error).__name__
            )

    return (
        "La busqueda web no pudo completarse por un "
        "problema de conexion o del servicio externo. "
        "No se ha comprobado la existencia de las fuentes."
    )

# ==========================================
# HERRAMIENTA DE SCRAPING
# ==========================================

@tool
def consultar_pagina(url: str) -> str:
    """
    Extrae contenido textual de una pagina web autorizada.
    Utiliza esta herramienta cuando el estudiante solicite
    analizar, leer o resumir una pagina web.
    Devuelve el contenido extraido y su fuente.
    """

    print("\n===== HERRAMIENTA SCRAPING ACTIVADA =====")

    return extraer_pagina(url)

# ==========================================
# PREPARAR HERRAMIENTAS DEL AGENTE
# ==========================================

def obtener_herramientas(usuario, archivo_id=None):

    return [
        crear_herramienta_rag(usuario, archivo_id),
        buscar_conocimientos,
        buscar_web,
        consultar_pagina
    ]

# ==========================================
# PRUEBAS DIRECTAS
# ==========================================

if __name__ == "__main__":

    herramientas = obtener_herramientas("prueba_pc1")

    print("===== HERRAMIENTAS DISPONIBLES =====")

    for herramienta in herramientas:

        print("Herramienta:", herramienta.name)

        print(
            "Parametros:",
            herramienta.args
        )

    print("\n===== PRUEBA DE CONOCIMIENTOS =====")

    print(
        buscar_conocimientos.invoke({
            "pregunta": "Que es Scrum"
        })
    )

    print("\n===== PRUEBA DE BUSQUEDA WEB =====")

    print(
        buscar_web.invoke({
            "consulta": "Scrum Guide official"
        })
    )

    print("\n===== PRUEBA RAG SIN DOCUMENTOS =====")

    herramienta_rag = herramientas[0]

    print(
        herramienta_rag.invoke({
            "pregunta": "Que es Scrum"
        })
    )

    print("\n===== PRUEBA DE SCRAPING =====")

    print(
        consultar_pagina.invoke({
            "url": "https://scrumguides.org/scrum-guide.html"
        })
    )