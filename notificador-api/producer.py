import json
import os

from aiokafka import AIOKafkaProducer

# Se lee de variable de entorno con un valor por defecto para desarrollo local.
# Cuando dockericemos el servicio (Paso 10), "localhost:9092" cambiará a
# "kafka:9092" (el nombre del servicio dentro de la red de Docker), y no
# tendremos que tocar este archivo: solo la variable de entorno en el compose.
KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

# Nombre del tópico al que este servicio publica. Lo dejamos como constante
# explícita (no como string suelto en el código) para que sea fácil ubicarlo
# y para que coincida exactamente con lo que el worker va a consumir.
TOPIC_NOTIFICACIONES = "notificaciones"

# El productor se crea una sola vez y se reutiliza durante toda la vida del
# proceso — crear una conexión nueva por cada request sería costoso e
# innecesario. Por eso vive como variable de módulo, inicializada en None
# hasta que start_producer() la reemplace con una instancia real.
producer: AIOKafkaProducer | None = None


async def start_producer() -> None:
    """Arranca el productor y abre la conexión con Kafka.

    Se llama una sola vez, en el evento de startup de FastAPI (ver main.py).
    Si Kafka no está disponible en este punto, aiokafka lanza una excepción
    aquí mismo — por eso este es el checkpoint donde se detecta si el
    contenedor de Kafka no está corriendo o no es alcanzable.
    """
    global producer
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        # Kafka transporta bytes, no objetos Python. Este serializador
        # convierte cualquier dict que le pasemos a JSON y luego a bytes,
        # para no tener que hacerlo manualmente cada vez que publicamos.
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    await producer.start()


async def stop_producer() -> None:
    """Cierra la conexión limpiamente al apagar la aplicación.

    Sin esto, al detener el servidor la conexión TCP con Kafka quedaría
    abierta hasta que el sistema operativo la cierre por timeout.
    """
    if producer is not None:
        await producer.stop()


async def publish_notificacion(evento: dict) -> None:
    """Publica un evento en el tópico de notificaciones.

    Usamos send_and_wait (no send) a propósito: send_and_wait espera la
    confirmación del broker antes de continuar. Es más lento que send(),
    pero para este laboratorio nos interesa que, si algo falla en la
    publicación, el error se vea de inmediato en el endpoint que llama a
    esta función — no que desaparezca en segundo plano.
    """
    if producer is None:
        raise RuntimeError("El productor de Kafka no ha sido inicializado.")
    await producer.send_and_wait(TOPIC_NOTIFICACIONES, evento)