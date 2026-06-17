import asyncio

from consumer import consumir_notificaciones
from storage import init_db


if __name__ == "__main__":
    init_db()
    try:
        asyncio.run(consumir_notificaciones())
    except KeyboardInterrupt:
        # Sin este bloque, Ctrl+C propaga un traceback completo de
        # asyncio. No es un error real — solo lo capturamos para que la
        # salida del programa se vea intencional, no como un fallo.
        print("Worker detenido.")