import os
import asyncio
import json
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from starlette.concurrency import run_in_threadpool

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from psycopg.rows import dict_row, tuple_row
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import HumanMessage, AIMessage

from conexion_db import conectar_db
from agente import crear_agente
from lector_archivos import leer_archivo, EXTENSIONES_PERMITIDAS, TAMANO_MAXIMO
from base_vectorial import guardar_fragmentos
from autenticacion import crear_usuarios, verificar_usuario, registrar_usuario

load_dotenv(Path(__file__).resolve().parent / ".env")

crear_usuarios()

sesiones_activas = {}

DURACION_SESION = timedelta(hours=8)


class DatosLogin(BaseModel):
    usuario: str
    contrasena: str


def validar_token(token):
    if not token:
        return None

    sesion = sesiones_activas.get(token)

    if sesion is None:
        return None

    if datetime.now(timezone.utc) >= sesion["expira"]:
        sesiones_activas.pop(token, None)
        return None

    return sesion["usuario"]


app = FastAPI(
    title="UniSoft IA",
    description="Tutor especializado en Ingenieria de Software",
    version="3.0.0"
)


class DatosRegistro(BaseModel):
    usuario: str
    contrasena: str
    confirmacion: str


@app.post("/auth/register", status_code=201)
def registrar(datos: DatosRegistro):
    try:
        creado = registrar_usuario(datos.usuario, datos.contrasena, datos.confirmacion)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not creado:
        raise HTTPException(status_code=409, detail="El usuario ya existe.")
    return {"mensaje": "Usuario registrado correctamente."}


@app.post("/auth/login")
def iniciar_sesion(datos: DatosLogin):

    usuario = datos.usuario.strip()

    if not verificar_usuario(
        usuario,
        datos.contrasena
    ):

        raise HTTPException(
            status_code=401,
            detail="Usuario o contrasena incorrectos."
        )

    token = secrets.token_urlsafe(32)

    sesiones_activas[token] = {

        "usuario": usuario,

        "expira": (
            datetime.now(timezone.utc)
            + DURACION_SESION
        )
    }

    return {

        "mensaje": "Inicio de sesion correcto.",

        "usuario": usuario,

        "token": token,

        "tipo": "Bearer"
    }


# ==========================================
# CONSULTAR SESION
# ==========================================

@app.get("/auth/me")
def consultar_sesion(request: Request):

    autorizacion = request.headers.get(
        "Authorization", ""
    )

    if not autorizacion.startswith("Bearer "):

        raise HTTPException(
            status_code=401,
            detail="No autenticado."
        )

    token = autorizacion[7:].strip()

    usuario = validar_token(token)

    if usuario is None:

        raise HTTPException(
            status_code=401,
            detail="Sesion invalida."
        )

    return {
        "usuario": usuario,
        "rol": "estudiante"
    }


# ==========================================
# CERRAR SESION
# ==========================================

@app.post("/auth/logout")
def cerrar_sesion(request: Request):

    autorizacion = request.headers.get(
        "Authorization", ""
    )

    if autorizacion.startswith("Bearer "):

        token = autorizacion[7:].strip()

        sesiones_activas.pop(token, None)

    return {
        "mensaje": "Sesion cerrada correctamente."
    }


# ==========================================
# ARCHIVOS DE ESTUDIANTES (POSTGRESQL)
# ==========================================

CARPETA_UPLOADS = Path(__file__).resolve().parent / "uploads"
CARPETA_UPLOADS.mkdir(parents=True, exist_ok=True)


def conectar_archivos():

    conexion = conectar_db()

    conexion.row_factory = dict_row

    return conexion


def preparar_tabla_archivos():
    """Verifica que la tabla previamente migrada exista; no la recrea."""
    with conectar_archivos() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT to_regclass('public.archivos_estudiantes') AS tabla")
            if cursor.fetchone()["tabla"] is None:
                raise RuntimeError(
                    "No existe public.archivos_estudiantes en PostgreSQL. "
                    "Verifica la migracion antes de iniciar UniSoft."
                )


preparar_tabla_archivos()


def usuario_archivos(request: Request) -> str:
    autorizacion = request.headers.get("Authorization", "")
    if not autorizacion.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Debes iniciar sesion.")

    usuario = validar_token(autorizacion[7:].strip())
    if usuario is None:
        raise HTTPException(status_code=401, detail="Sesion invalida o expirada.")
    return usuario


@app.post("/archivos/subir")
def subir_archivo(request: Request, archivo: UploadFile = File(...)):
    usuario = usuario_archivos(request)
    nombre = Path((archivo.filename or "").replace("\\", "/")).name
    extension = Path(nombre).suffix.lower()

    if not nombre or extension not in EXTENSIONES_PERMITIDAS:
        raise HTTPException(status_code=400, detail="Formato no permitido.")

    contenido = archivo.file.read(TAMANO_MAXIMO + 1)
    archivo.file.close()
    if not contenido:
        raise HTTPException(status_code=400, detail="El archivo esta vacio.")
    if len(contenido) > TAMANO_MAXIMO:
        raise HTTPException(status_code=413, detail="El archivo supera 5 MB.")

    try:
        texto = leer_archivo(nombre, contenido)
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"No se pudo leer el archivo: {error}"
        ) from error

    identificador = str(uuid.uuid4())
    nombre_guardado = identificador + extension
    ruta = CARPETA_UPLOADS / nombre_guardado

    try:
        ruta.write_bytes(contenido)
        with conectar_archivos() as conexion:
            conexion.execute(
                """
                INSERT INTO public.archivos_estudiantes
                (id, usuario, nombre_original, nombre_guardado,
                 extension, tamano, fecha_subida)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    identificador, usuario, nombre, nombre_guardado,
                    extension, len(contenido),
                    datetime.now(timezone.utc).isoformat()
                )
            )
            conexion.row_factory = tuple_row
            cantidad = guardar_fragmentos(conexion, identificador, usuario, texto)
    except Exception:
        ruta.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="No se pudo guardar el archivo.")

    return {
        "id": identificador,
        "nombre": nombre,
        "tamano": len(contenido),
        "fragmentos": cantidad,
        "mensaje": "Archivo subido e indexado correctamente."
    }


@app.get("/archivos/contenido/{identificador}")
def contenido_archivo(identificador: str, request: Request):
    usuario = usuario_archivos(request)
    try:
        uuid.UUID(identificador)
    except ValueError:
        raise HTTPException(status_code=400, detail="Identificador invalido.")

    with conectar_archivos() as conexion:
        registro = conexion.execute(
            """
            SELECT nombre_original, nombre_guardado
            FROM public.archivos_estudiantes
            WHERE id = %s AND usuario = %s
            """,
            (identificador, usuario)
        ).fetchone()

    if registro is None:
        raise HTTPException(status_code=404, detail="Archivo no encontrado.")

    ruta = (CARPETA_UPLOADS / registro["nombre_guardado"]).resolve()
    if ruta.parent != CARPETA_UPLOADS.resolve():
        raise HTTPException(status_code=400, detail="Ruta de archivo invalida.")
    if not ruta.is_file():
        raise HTTPException(status_code=404, detail="Archivo no disponible.")

    try:
        texto = leer_archivo(registro["nombre_original"], ruta.read_bytes())
    except Exception:
        raise HTTPException(status_code=422, detail="No se pudo extraer el texto.")

    return {
        "id": identificador,
        "nombre": registro["nombre_original"],
        "contenido": texto
    }


# ==========================================
# HISTORIAL DE CONVERSACIONES
# ==========================================

# ==========================================
# CONVERSACIONES Y MEMORIA LANGCHAIN
# ==========================================

bloqueo_chats = Lock()
chats_en_ejecucion = set()


def validar_sesion(sesion):
    try:
        return str(uuid.UUID(sesion))
    except (ValueError, TypeError):
        raise HTTPException(400, "Sesion invalida.")


def reservar_chat(sesion):
    with bloqueo_chats:
        if sesion in chats_en_ejecucion:
            raise HTTPException(409, "Conversacion ocupada.")
        chats_en_ejecucion.add(sesion)


def liberar_chat(sesion):
    with bloqueo_chats:
        chats_en_ejecucion.discard(sesion)


def configuracion_chat(usuario, sesion):
    return {
        "configurable": {"thread_id": f"web:{usuario}:{sesion}"},
        "recursion_limit": 12
    }


def registrar_chat(sesion, usuario, mensaje):
    titulo = " ".join(mensaje.split())[:150] or "Nuevo chat"
    with conectar_archivos() as conexion:
        conexion.execute("""
            INSERT INTO public.chats_estudiantes (session_id, usuario, titulo)
            VALUES (%s, %s, %s)
            ON CONFLICT (session_id) DO NOTHING
        """, (sesion, usuario, titulo))
        registro = conexion.execute("""
            UPDATE public.chats_estudiantes SET ultima_actividad = NOW()
            WHERE session_id = %s AND usuario = %s RETURNING session_id
        """, (sesion, usuario)).fetchone()
        if registro is None:
            raise HTTPException(404, "Conversacion no disponible.")


def verificar_chat(sesion, usuario):
    with conectar_archivos() as conexion:
        chat = conexion.execute("""
            SELECT session_id, titulo FROM public.chats_estudiantes
            WHERE session_id = %s AND usuario = %s
        """, (sesion, usuario)).fetchone()
    if chat is None:
        raise HTTPException(404, "Conversacion no disponible.")
    return chat


def separar_documento(usuario, mensaje):
    marca = re.search(r"\nDOCUMENTO ADJUNTO: ([0-9a-fA-F-]{36})\s*$", mensaje)
    if not marca:
        return mensaje.strip(), None
    archivo_id = validar_sesion(marca.group(1))
    with conectar_archivos() as conexion:
        registro = conexion.execute("""
            SELECT id FROM public.archivos_estudiantes
            WHERE id = %s AND usuario = %s
        """, (archivo_id, usuario)).fetchone()
    if registro is None:
        raise HTTPException(404, "Documento no disponible.")
    return mensaje[:marca.start()].strip(), archivo_id


def convertir_contenido_texto(contenido):
    if isinstance(contenido, str):
        return contenido

    partes = []
    if isinstance(contenido, list):
        for bloque in contenido:
            if isinstance(bloque, str):
                partes.append(bloque)
            elif isinstance(bloque, dict) and bloque.get("type") == "text":
                texto = bloque.get("text")
                if isinstance(texto, str):
                    partes.append(texto)

    return "".join(partes)


def generar_respuesta(usuario, sesion, pregunta, archivo_id):
    try:
        with conectar_db(autocommit=True) as conexion:
            conexion.row_factory = dict_row
            memoria = PostgresSaver(conexion)
            agente = crear_agente(usuario, archivo_id=archivo_id, checkpointer=memoria)
            entrada = pregunta
            if archivo_id:
                entrada += "\n[El estudiante adjunto un documento. Consulta buscar_documentos para responder sobre el archivo.]"
            resultado = agente.invoke(
                {"messages": [{"role": "user", "content": entrada}]},
                config=configuracion_chat(usuario, sesion)
            )
            respuesta = convertir_contenido_texto(resultado["messages"][-1].content)
            if not respuesta.strip():
                raise ValueError("Respuesta vacia")
            return respuesta
    finally:
        liberar_chat(sesion)


@app.post("/agents/unisoft-ia/runs")
async def ejecutar_chat(request: Request, message: str = Form(...),
                        session_id: str = Form(""), stream: bool = Form(True)):
    usuario = usuario_archivos(request)
    pregunta, archivo_id = await run_in_threadpool(separar_documento, usuario, message)
    if not pregunta:
        raise HTTPException(400, "Pregunta vacia.")
    sesion = validar_sesion(session_id) if session_id else str(uuid.uuid4())
    reservar_chat(sesion)
    try:
        await run_in_threadpool(registrar_chat, sesion, usuario, pregunta)
    except BaseException:
        liberar_chat(sesion)
        raise
    run_id = str(uuid.uuid4())
    tarea = asyncio.create_task(run_in_threadpool(generar_respuesta, usuario, sesion, pregunta, archivo_id))
    # Mantener la tarea activa aunque el navegador cierre la conexion.
    tarea.add_done_callback(lambda t: t.exception() if not t.cancelled() else None)
    if not stream:
        try:
            respuesta = await asyncio.shield(tarea)
            return {"content": respuesta, "session_id": sesion, "run_id": run_id}
        except Exception as error:
            print("Error LangChain:", type(error).__name__)
            raise HTTPException(503, "No se pudo ejecutar el agente.") from error

    def evento(tipo, contenido=""):
        datos = {"event": tipo, "content": contenido, "session_id": sesion, "run_id": run_id}
        return "data: " + json.dumps(datos, ensure_ascii=False) + "\n\n"

    async def eventos():
        yield evento("RunStarted")
        yield evento("ModelRequestStarted")
        try:
            while not tarea.done():
                terminadas, _ = await asyncio.wait({tarea}, timeout=10)
                if not terminadas:
                    yield ": keep-alive\n\n"
            respuesta = tarea.result()
            yield evento("RunContent", respuesta)
            yield evento("RunCompleted")
        except Exception as error:
            print("Error LangChain:", type(error).__name__)
            yield evento("RunError", "No se pudo ejecutar el agente.")

    return StreamingResponse(eventos(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})


@app.get("/chats")
def listar_chats(request: Request):
    usuario = usuario_archivos(request)
    with conectar_archivos() as conexion:
        return conexion.execute("""
            SELECT session_id, titulo, fecha_creacion, ultima_actividad
            FROM public.chats_estudiantes WHERE usuario = %s
            ORDER BY ultima_actividad DESC
        """, (usuario,)).fetchall()


@app.get("/chats/{sesion}")
def recuperar_chat(sesion: str, request: Request):
    usuario = usuario_archivos(request)
    sesion = validar_sesion(sesion)
    reservar_chat(sesion)
    try:
        chat = verificar_chat(sesion, usuario)
        with conectar_db(autocommit=True) as conexion:
            conexion.row_factory = dict_row
            memoria = PostgresSaver(conexion)
            agente = crear_agente(usuario, checkpointer=memoria)
            estado = agente.get_state(configuracion_chat(usuario, sesion))
        mensajes = []
        for mensaje in estado.values.get("messages", []):
            if isinstance(mensaje, HumanMessage):
                contenido = mensaje.content
                if isinstance(contenido, str):
                    contenido = contenido.removesuffix("\n[El estudiante adjunto un documento. Consulta buscar_documentos para responder sobre el archivo.]")
                    mensajes.append({"role": "user", "content": contenido})
            elif isinstance(mensaje, AIMessage) and not mensaje.tool_calls and mensaje.content:
                contenido = convertir_contenido_texto(mensaje.content)
                if contenido.strip():
                    mensajes.append({"role": "assistant", "content": contenido})
        return {**chat, "mensajes": mensajes}
    finally:
        liberar_chat(sesion)


class DatosTitulo(BaseModel):
    titulo: str


@app.patch("/chats/{sesion}")
def renombrar_chat(sesion: str, datos: DatosTitulo, request: Request):
    usuario = usuario_archivos(request)
    try:
        sesion = str(uuid.UUID(sesion))
    except ValueError:
        raise HTTPException(400, "Sesion invalida.")
    titulo = datos.titulo.strip()
    if not titulo or len(titulo) > 150:
        raise HTTPException(400, "El titulo debe tener entre 1 y 150 caracteres.")
    with conectar_archivos() as conexion:
        chat = conexion.execute("""
            UPDATE public.chats_estudiantes SET titulo = %s
            WHERE session_id = %s AND usuario = %s
            RETURNING session_id, titulo
        """, (titulo, sesion, usuario)).fetchone()
        if chat is None:
            raise HTTPException(404, "Conversacion no disponible.")
    return chat


@app.delete("/chats/{sesion}")
def eliminar_chat(sesion: str, request: Request):
    usuario = usuario_archivos(request)
    sesion = validar_sesion(sesion)
    reservar_chat(sesion)
    try:
        with conectar_archivos() as conexion:
            chat = conexion.execute("""
                SELECT session_id FROM public.chats_estudiantes
                WHERE session_id = %s AND usuario = %s FOR UPDATE
            """, (sesion, usuario)).fetchone()
            if chat is None:
                raise HTTPException(404, "Conversacion no disponible.")
            thread_id = configuracion_chat(usuario, sesion)["configurable"]["thread_id"]
            for tabla in ("checkpoint_writes", "checkpoint_blobs", "checkpoints"):
                conexion.execute(f"DELETE FROM public.{tabla} WHERE thread_id = %s", (thread_id,))
            conexion.execute("""
                DELETE FROM public.chats_estudiantes
                WHERE session_id = %s AND usuario = %s
            """, (sesion, usuario))
        return {"mensaje": "Conversacion eliminada correctamente.", "session_id": sesion}
    finally:
        liberar_chat(sesion)


if __name__ == "__main__":
    puerto = int(os.getenv("PORT", "7777"))

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=puerto
    )