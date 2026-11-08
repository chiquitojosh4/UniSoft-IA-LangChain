
import sqlite3
import hashlib
import hmac
import secrets
from pathlib import Path

BASE_DATOS = Path(__file__).parent / "usuarios.db"

ESTUDIANTES = {
    "estudiante1": "Estudiante123!",
    "estudiante2": "Estudiante456!",
    "estudiante3": "Estudiante789!"
}


def generar_hash(contrasena, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)

    hash_contrasena = hashlib.pbkdf2_hmac(
        "sha256",
        contrasena.encode("utf-8"),
        salt,
        200000
    )

    return salt.hex(), hash_contrasena.hex()


def crear_usuarios():
    with sqlite3.connect(BASE_DATOS) as conexion:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT UNIQUE NOT NULL,
                salt TEXT NOT NULL,
                contrasena_hash TEXT NOT NULL
            )
        """)

        for usuario, contrasena in ESTUDIANTES.items():
            salt, hash_contrasena = generar_hash(contrasena)

            conexion.execute("""
                INSERT OR IGNORE INTO usuarios
                (usuario, salt, contrasena_hash)
                VALUES (?, ?, ?)
            """, (usuario, salt, hash_contrasena))

    print("Usuarios de prueba preparados correctamente.")


def verificar_usuario(usuario, contrasena):
    with sqlite3.connect(BASE_DATOS) as conexion:
        resultado = conexion.execute("""
            SELECT salt, contrasena_hash
            FROM usuarios
            WHERE usuario = ?
        """, (usuario,)).fetchone()

    if resultado is None:
        return False

    salt_guardado, hash_guardado = resultado

    _, hash_calculado = generar_hash(
        contrasena,
        bytes.fromhex(salt_guardado)
    )

    return hmac.compare_digest(hash_calculado, hash_guardado)


if __name__ == "__main__":
    crear_usuarios()

    print("Prueba correcta:",
          verificar_usuario("estudiante1", "Estudiante123!"))

    print("Prueba incorrecta:",
          verificar_usuario("estudiante1", "claveincorrecta"))
