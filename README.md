# dojo_kafka

Dojo de programación que enseña notificaciones asíncronas con Apache Kafka mediante dos servicios completamente independientes y contenerizados.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-laboratorio%20completo-green.svg)]()

## Descripción

dojo_kafka es un laboratorio guiado que conecta una API REST a Kafka mediante un productor y un consumidor desacoplados. El objetivo no es dominar Kafka a fondo, sino entender por qué existe: dos servicios que nunca se llaman directamente entre sí, comunicados únicamente a través de un tópico, cada uno desplegable y escalable de forma independiente.

- **notificador-api:** servicio FastAPI que expone un endpoint para crear notificaciones y las publica en Kafka.
- **notificador-worker:** proceso independiente, sin interfaz HTTP, que consume del mismo tópico y persiste cada notificación en SQLite.

Este laboratorio corre completamente en local sobre contenedores Docker. No incluye despliegue en la nube.

## Arquitectura

```
Cliente
   ↓ POST /notificaciones
notificador-api  ──publica──►  Kafka (tópico: notificaciones)  ──consume──►  notificador-worker
                                                                                     ↓
                                                                                  SQLite
```

Ninguno de los dos servicios conoce la dirección del otro — solo el nombre del tópico. Cada uno tiene su propia copia del contrato de datos (`schemas.py`), no compartida ni importada entre ambos.

Documento de referencia:

- `docs/Dojo_Notificaciones_Kafka_Guia.docx` — guía paso a paso completa, con todo el código comentado, la actividad de reflexión y la sección de solución de problemas comunes.

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.13 |
| Framework API | FastAPI + Uvicorn |
| Cliente Kafka | aiokafka |
| Contrato de datos | Pydantic |
| Persistencia (worker) | SQLite (librería estándar) |
| Broker de mensajería | Apache Kafka (`apache/kafka`, modo KRaft, sin Zookeeper) |
| Orquestación local | Docker Compose v2 |

## Requisitos previos

- Docker Desktop 4.20 o superior, con soporte para Docker Compose v2.
- Git 2.40 o superior.
- Python 3.10 o superior (solo para desarrollo local fuera de contenedores).
- VS Code (recomendado). En Windows, se recomienda Git Bash como terminal.

## Inicio rápido

### 1. Clonar el repositorio

```bash
git clone https://github.com/manusixx/dojo_kafka.git
cd dojo_kafka
```

### 2. Levantar el stack completo

```bash
docker-compose up -d --build
```

### 3. Verificar que todo está corriendo

```bash
docker ps
```

Debes ver los tres contenedores en estado `Up`, y `kafka` además como `healthy`:

| Servicio | Puerto |
|---|---|
| kafka | 9092 |
| notificador-api | 8000 |
| notificador-worker | (sin puerto expuesto — no es un servidor web) |

### 4. Probar el productor

Abre **http://localhost:8000/docs** y ejecuta `POST /notificaciones` con:

```json
{
  "mensaje": "Hola Kafka"
}
```

### 5. Verificar que el worker la consumió y persistió

```bash
docker logs notificador-worker
```

Debe aparecer la línea `Notificación recibida y persistida` con el mensaje enviado.

### 6. Consultar lo persistido en SQLite

```bash
docker exec notificador-worker python -c "import sqlite3; con = sqlite3.connect('/app/data/notificaciones.db'); print(con.execute('SELECT * FROM notificaciones').fetchall())"
```

En Windows con Git Bash, antepón `MSYS_NO_PATHCONV=1` a este comando.

## Comandos útiles

```bash
# Ver logs de un servicio
docker logs notificador-worker -f
docker logs notificador-api -f

# Listar los tópicos de Kafka
MSYS_NO_PATHCONV=1 docker exec -it kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list

# Leer un tópico desde el principio (verificación cruda, sin pasar por el worker)
MSYS_NO_PATHCONV=1 docker exec -it kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic notificaciones --from-beginning

# Reconstruir y relanzar todo desde cero
docker-compose down -v
docker-compose up -d --build
```

## Estructura del repositorio

```
dojo_kafka/
├── docker-compose.yml
├── notificador-api/
│   ├── main.py            # Endpoint POST /notificaciones + lifespan
│   ├── producer.py         # Productor aiokafka
│   ├── schemas.py          # Contrato Pydantic (NotificacionEvent)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── notificador-worker/
│   ├── main.py             # Punto de entrada del consumidor
│   ├── consumer.py         # Consumidor aiokafka con group_id explícito
│   ├── schemas.py          # Copia independiente del contrato
│   ├── storage.py          # Persistencia idempotente en SQLite
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── docs/
│   └── Dojo_Notificaciones_Kafka_Guia.docx
└── README.md
```

## Flujo de trabajo

1. Trabajar en la rama personal (`mpastrana`).
2. Validar localmente el ciclo completo: `docker-compose down -v && docker-compose up -d --build`.
3. Push y PR a `develop`.
4. Mergear a `develop` una vez revisado.
5. PR de `develop` a `main` al cerrar la iteración.

`main` y `develop` están protegidas (restricción de borrado, PR obligatorio, sin force-push). `mpastrana` no tiene restricciones — es la rama de trabajo directo.

## Estado del proyecto

| Paso | Estado | Descripción |
|---|---|---|
| 1 | ✅ Completado | Kafka con Docker (KRaft, sin Zookeeper) |
| 2 | ✅ Completado | Proyecto notificador-api |
| 3 | ✅ Completado | Esquema del evento (contrato Pydantic) |
| 4 | ✅ Completado | Productor con aiokafka |
| 5 | ✅ Completado | Endpoint POST /notificaciones |
| 6 | ✅ Completado | Prueba del productor (Swagger + tópico) |
| 7 | ✅ Completado | Proyecto notificador-worker |
| 8 | ✅ Completado | Consumidor con group_id explícito |
| 9 | ✅ Completado | Persistencia idempotente en SQLite |
| 10 | ✅ Completado | Dockerización de ambos servicios |
| 11 | ✅ Completado | docker-compose.yml completo (Kafka + API + worker) |
| 12 | ✅ Completado | Prueba end-to-end desde cero |
| 13+ | 🔜 Futuro | CI/CD, despliegue en la nube |

## Créditos

- Dirección de desarrollo: Manuel Alejandro Pastrana Pardo, PhD.
- Universidad del Valle — Escuela de Ingeniería de Sistemas y Computación.

## Licencia

MIT — ver `LICENSE`.
