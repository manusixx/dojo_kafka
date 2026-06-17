import json
import os

from aiokafka import AIOKafkaConsumer

from schemas import NotificacionEvent
from storage import guardar_notificacion

KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPIC_NOTIFICACIONES = "notificaciones"

# Identifica a este consumidor ante Kafka. Si en el futuro levantáramos
# una segunda instancia de este worker con el mismo group_id, Kafka
# repartiría las particiones del tópico entre ambas en vez de que las dos
# reciban todos los mensajes.
GROUP_ID = "notificador-worker-group"


async def consumir_notificaciones() -> None:
    consumer = AIOKafkaConsumer(
        TOPIC_NOTIFICACIONES,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=GROUP_ID,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        # Solo aplica la primera vez que este group_id consume: arranca
        # desde el inicio del tópico en vez de solo ver mensajes nuevos.
        auto_offset_reset="earliest",
    )
    await consumer.start()
    try:
        async for mensaje in consumer:
            # Validamos contra el esquema antes de persistir, no después
            # — así un mensaje mal formado falla aquí con un error claro,
            # en vez de escribir basura en la base de datos.
            evento = NotificacionEvent(**mensaje.value)

            # timestamp.isoformat() convierte el datetime a texto, porque
            # SQLite no tiene un tipo de dato datetime nativo — todo lo
            # guarda como texto, número o blob.
            guardar_notificacion(evento.evento_id, evento.mensaje, evento.timestamp.isoformat())

            print(f"Notificación recibida y persistida: {evento}")
    finally:
        await consumer.stop()