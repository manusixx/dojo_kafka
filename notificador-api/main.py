from contextlib import asynccontextmanager

from fastapi import FastAPI

from producer import start_producer, stop_producer, publish_notificacion
from schemas import NotificacionEvent


# FastAPI soporta un único "lifespan": código que corre antes de que la app
# empiece a recibir requests, y código que corre después de que termine de
# recibirlas. Lo usamos para abrir y cerrar la conexión con Kafka una sola
# vez, en lugar de abrirla y cerrarla en cada request.
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Todo lo que va ANTES del yield corre al arrancar la aplicación.
    await start_producer()
    # El yield le entrega el control a FastAPI: aquí la app queda viva,
    # recibiendo requests, hasta que alguien la detiene (Ctrl+C).
    yield
    # Todo lo que va DESPUÉS del yield corre al apagar la aplicación,
    # incluso si se apaga con Ctrl+C — el lugar correcto para cerrar la
    # conexión con Kafka de forma ordenada.
    await stop_producer()


# Le pasamos nuestro lifespan a FastAPI para que lo ejecute automáticamente;
# no hace falta llamarlo a mano en ningún lado.
app = FastAPI(title="Notificador API", lifespan=lifespan)


# Endpoint mínimo de salud: no toca Kafka ni el productor, solo confirma que
# el proceso de FastAPI está vivo y respondiendo. Útil para diferenciar
# "el servidor no arrancó" de "el servidor arrancó pero Kafka falló".
@app.get("/health")
def health():
    return {"status": "UP", "service": "notificador-api"}


# response_model=NotificacionEvent le dice a FastAPI qué forma tiene la
# respuesta, y por eso Swagger sabe mostrarla en la documentación. Como el
# parámetro "evento" ya está tipado con NotificacionEvent, FastAPI valida
# automáticamente el body de la petición contra ese esquema antes de que
# el código de la función siquiera se ejecute.
@app.post("/notificaciones", response_model=NotificacionEvent)
async def crear_notificacion(evento: NotificacionEvent) -> NotificacionEvent:
    # El cliente que llama a este endpoint solo necesita enviar
    # {"mensaje": "..."}. Como evento_id y timestamp tienen default_factory
    # en el esquema (Paso 3), Pydantic los genera solo al construir el
    # objeto "evento" — aunque el cliente nunca los haya enviado.

    # model_dump(mode="json") convierte el objeto a un diccionario donde
    # también el timestamp (que es un objeto datetime de Python) queda
    # como string ISO 8601. Sin el mode="json", el serializador del
    # productor (json.dumps, en producer.py) fallaría, porque no sabe
    # convertir un datetime a JSON por sí solo.
    await publish_notificacion(evento.model_dump(mode="json"))

    # Devolvemos el mismo evento que se publicó, para que quien llamó al
    # endpoint pueda ver el evento_id y timestamp que se generaron del
    # lado del servidor — útil para confirmar en Swagger que sí se creó
    # correctamente.
    return evento