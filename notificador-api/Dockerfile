# Imagen base ligera: "slim" trae solo lo esencial para correr Python,
# sin las herramientas de compilación de la imagen completa — más rápida
# de descargar y con menos superficie de ataque.
FROM python:3.13-slim

# Todo lo que sigue se ejecuta dentro de esta carpeta del contenedor.
WORKDIR /app

# Copiamos primero solo requirements.txt (no todo el código) para
# aprovechar el cache de capas de Docker: si el código cambia pero las
# dependencias no, esta capa de instalación no se vuelve a ejecutar.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Ahora sí copiamos el resto del código de la aplicación.
COPY . .

# host 0.0.0.0 (no 127.0.0.1) es obligatorio aquí: dentro de un
# contenedor, "localhost" solo acepta conexiones que vengan de dentro del
# mismo contenedor — el mismo problema que ya resolvimos con Kafka en el
# Paso 1. Para que Docker pueda exponer este puerto hacia afuera, uvicorn
# debe escuchar en todas las interfaces.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]