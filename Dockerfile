FROM python:3.13-slim

# Hora de Madrid: las fechas se guardan en hora local y la comprobación de "fecha futura" usa la del
# contenedor, que por defecto es UTC.
ENV TZ=Europe/Madrid \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RUTA_BD=/datos/mantenimiento.db
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /aplicacion

# Primero las dependencias: así Docker no las reinstala cada vez que cambia el código.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY sql ./sql

# La aplicación no necesita permisos de administrador dentro del contenedor.
RUN useradd --create-home aplicacion && mkdir /datos && chown aplicacion /datos
USER aplicacion

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
