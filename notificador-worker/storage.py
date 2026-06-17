import os
import sqlite3

# SQLite es parte de la librería estándar de Python — no agrega ninguna
# dependencia nueva al proyecto, y nos da un archivo de base de datos real
# y consultable, en vez de guardar todo en una lista en memoria que se
# perdería al reiniciar el proceso (esto fue justo lo que ajustamos cuando
# revisamos si el diseño servía para el mundo real).
#
# Los datos persistentes viven bajo data/, separados del código de la
# app. Esto nos permite montar un volumen de Docker solo sobre data/ en
# el Paso 11 — así el archivo sobrevive a un docker-compose down/up, sin
# que el volumen tape el código que se copia al construir la imagen.
DATA_DIR = "data"
DB_PATH = os.path.join(DATA_DIR, "notificaciones.db")


def init_db() -> None:
    # os.makedirs crea la carpeta data/ si no existe todavía (por ejemplo,
    # la primera vez que el contenedor arranca con un volumen vacío).
    os.makedirs(DATA_DIR, exist_ok=True)
    # CREATE TABLE IF NOT EXISTS hace que esta función se pueda llamar en
    # cada arranque del worker sin error, sin necesidad de verificar antes
    # si la tabla ya existe.
    with sqlite3.connect(DB_PATH) as conexion:
        conexion.execute(
            """
            CREATE TABLE IF NOT EXISTS notificaciones (
                evento_id TEXT PRIMARY KEY,
                mensaje TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
            """
        )


def guardar_notificacion(evento_id: str, mensaje: str, timestamp: str) -> None:
    # INSERT OR IGNORE (en vez de un INSERT normal) es importante: Kafka
    # garantiza entrega "al menos una vez", no "exactamente una vez". Eso
    # significa que, en ciertos escenarios (por ejemplo, si el worker se
    # cae justo después de procesar un mensaje pero antes de confirmar el
    # offset), Kafka puede reenviar el mismo mensaje de nuevo al
    # reiniciar. Como evento_id es la clave primaria, un segundo intento
    # de insertar el mismo evento_id se ignora en silencio en vez de
    # fallar o duplicar la fila — así el worker queda protegido contra
    # procesar la misma notificación dos veces.
    with sqlite3.connect(DB_PATH) as conexion:
        conexion.execute(
            "INSERT OR IGNORE INTO notificaciones (evento_id, mensaje, timestamp) VALUES (?, ?, ?)",
            (evento_id, mensaje, timestamp),
        )