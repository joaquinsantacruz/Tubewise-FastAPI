# 1. Imagen base ligera de Python
FROM python:3.11-slim

# 2. Prepara variables de entorno
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# 3. Directorio de trabajo
WORKDIR /app

# 4. Instala dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 5. Copia requirements y instala
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copia el código fuente
COPY src/ ./src/

# 7. Expone el puerto en el que corre Uvicorn
EXPOSE 8000

# 8. Comando por defecto para lanzar la aplicación
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
