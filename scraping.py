
import requests
from bs4 import BeautifulSoup

from urllib.parse import urlparse


DOMINIOS_PERMITIDOS = (
    "scrumguides.org",
    "www.scrumguides.org",
    "scrum.org",
    "www.scrum.org",
    "python.org",
    "www.python.org",
    "docs.python.org",
    "omg.org",
    "www.omg.org",
    "agilemanifesto.org",
    "www.agilemanifesto.org"
)

def validar_url(url):

    try:

        datos = urlparse(url)

        return (
            datos.scheme == "https"
            and datos.hostname in DOMINIOS_PERMITIDOS
            and datos.username is None
            and datos.password is None
            and datos.port in (None, 443)
        )

    except ValueError:

        return False

# ==========================================
# SCRAPING DE PAGINAS WEB
# ==========================================

def extraer_pagina(url: str) -> str:
    """
    Extrae informacion de una pagina web publica
    utilizando requests y BeautifulSoup.
    """

    print("\n====================================")
    print("SCRAPING WEB ACTIVADO")
    print("URL solicitada:", url)
    print("====================================")

    if not validar_url(url):

        return (
        "Error: URL no permitida. "
        "Solo se pueden consultar fuentes autorizadas."
    )

    try:
        respuesta = requests.get(
            url,
            timeout=15,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        respuesta = requests.get(
            url,
            timeout=15,
            allow_redirects=False,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        if 300 <= respuesta.status_code < 400:
            return "Error: redireccion no permitida."

        soup = BeautifulSoup(
            respuesta.text,
            "html.parser"
        )

        # Eliminar elementos que no aportan
        # informacion relevante.
        for elemento in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "noscript"
        ]):
            elemento.decompose()

        titulo = (
            soup.title.get_text(" ", strip=True)
            if soup.title
            else "Sin titulo"
        )

        contenido = []
        textos_encontrados = set()

        # Extraer encabezados, parrafos y listas.
        for elemento in soup.find_all([
            "h1", "h2", "h3", "h4", "p", "li"
        ]):
            texto = elemento.get_text(
                " ",
                strip=True
            )

            if (
                texto
                and len(texto) >= 10
                and texto not in textos_encontrados
            ):
                contenido.append(texto)
                textos_encontrados.add(texto)

        resultado = "\n\n".join(contenido)

        if not resultado.strip():
            print("SCRAPING: No se encontro texto.")
            return (
                "No se encontro contenido textual "
                "en la pagina solicitada."
            )

        print("SCRAPING COMPLETADO CORRECTAMENTE")
        print("Titulo:", titulo)
        print("Caracteres extraidos:", len(resultado))

        return (
            f"FUENTE: {url}\n"
            f"TITULO: {titulo}\n\n"
            "CONTENIDO EXTRAIDO DE LA WEB:\n"
            f"{resultado[:6000]}\n\n"
            "FIN DEL CONTENIDO EXTRAIDO."
        )

    except requests.RequestException as error:
        print("ERROR DE SCRAPING:", error)

        return (
            "No se pudo consultar la pagina: "
            f"{error}"
        )


# ==========================================
# PRUEBA DIRECTA
# ==========================================

if __name__ == "__main__":

    url_prueba = (
        "https://scrumguides.org/scrum-guide.html"
    )

    resultado = extraer_pagina(url_prueba)

    print("\nRESULTADO DEL SCRAPING:\n")
    print(resultado)
