# 1. Imagen base — Python 3.12 sobre Debian slim (chico pero funcional)
FROM python:3.12-slim

# 2. Metadata (buena práctica, no afecta ejecución)
LABEL maintainer="cristian"
LABEL description="ETL: carga sales.csv a Postgres"

# 3. Directorio de trabajo dentro del container
WORKDIR /app

# 4. Copiar requirements PRIMERO — truco de cache layers (explico abajo)
COPY requirements.txt .

# 5. Instalar dependencias Python
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copiar el código (este paso se invalida cada vez que cambiás el script)
COPY load_sales.py .

# 7. Comando por defecto cuando se corra el container
CMD ["python", "load_sales.py"]