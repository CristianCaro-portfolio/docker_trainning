# Docker ETL: CSV → Postgres

Un ETL containerizado mínimo pero completo que carga datos de ventas desde un CSV a una base Postgres. Proyecto de aprendizaje para dominar los fundamentos de Docker: Dockerfile, imágenes custom, volumes, networks y Docker Compose.

## Qué demuestra este proyecto

- **Dockerfile con cache layers optimizado** — dependencias y código en capas separadas
- **Separación código/datos** — el código vive dentro de la imagen (inmutable); los datos se montan como volume
- **Dos tipos de volumes** — bind mount para el CSV, named volume para la persistencia de Postgres
- **Service discovery** — el servicio ETL se conecta a Postgres por nombre de servicio (no por IP)
- **Healthcheck + `depends_on`** — arranque ordenado: el ETL espera a que Postgres esté listo
- **Configuración por environment variables** — el mismo código corre en cualquier entorno
- **Idempotencia** — el ETL se puede re-ejecutar sin romperse (`CREATE TABLE IF NOT EXISTS` + `ON CONFLICT DO UPDATE`)

## Stack

- Python 3.12 (slim)
- Postgres 16 (alpine)
- Docker Compose

## Estructura del proyecto

```
docker-etl-csv/
├── data/
│   └── sales.csv          # dataset de entrada (10 filas de ventas)
├── load_sales.py          # script ETL
├── requirements.txt       # psycopg2-binary
├── Dockerfile             # imagen del ETL
├── docker-compose.yml     # orquestación: postgres + etl
├── .dockerignore          # excluye data/, .git, __pycache__, etc.
└── README.md
```

## Cómo correrlo

### Requisitos previos

- Docker Desktop instalado y corriendo
- Puerto 5432 libre en tu máquina (o cambialo en `docker-compose.yml`)

### Ejecución en 3 comandos

```bash
# 1. Levantar postgres + ejecutar el ETL
docker compose up

# 2. Verificar los datos cargados
docker exec -it etl_postgres psql -U etl_user -d sales_db -c "SELECT COUNT(*) FROM sales;"

# 3. Apagar todo (los datos persisten en el named volume)
docker compose down
```

El output esperado del paso 1 termina con:

```
etl_job | [ETL] conectando a postgres:5432/sales_db como etl_user
etl_job | [ETL] leídas 10 filas de /app/data/sales.csv
etl_job | [ETL] carga OK — la tabla sales tiene 10 filas
etl_job exited with code 0
```

## Decisiones de diseño

### Por qué el CSV se monta como volume (no se copia a la imagen)

El código es inmutable y versionado; los datos son mutables y externos. Meter el CSV dentro de la imagen rompe ambos principios:

- La imagen crecería con cada dataset distinto
- Cambiar el CSV requeriría rebuildear la imagen completa
- La misma imagen no serviría para procesar diferentes archivos

El `.dockerignore` excluye `data/` del build context y el `docker-compose.yml` monta `./data:/app/data` como bind mount al ejecutar el container.

### Por qué `postgres_data` es un named volume (no bind mount)

Postgres necesita un sistema de archivos con permisos específicos y I/O eficiente. Los named volumes los gestiona Docker directamente: mejor rendimiento, menos problemas de permisos entre sistemas operativos, y sobreviven a `docker compose down` (se eliminan solo con `docker compose down -v`).

### Por qué el script usa `os.getenv(...)` con defaults

El script lee toda la configuración (host, puerto, credenciales, ruta del CSV) desde variables de entorno. Los defaults `localhost`/`etl_user`/etc. permiten correrlo directamente (sin Docker) contra un Postgres local durante desarrollo. Dentro del container, Compose inyecta los valores correctos vía `environment:`. Un solo binario, múltiples entornos — esto es el [principio III de los 12 factores](https://12factor.net/config).

### Por qué `ON CONFLICT DO UPDATE`

En arquitecturas de containers los jobs pueden morir y reintentarse. Un INSERT puro fallaría en el segundo intento con error de llave duplicada. El upsert hace el job **idempotente**: se puede ejecutar N veces con el mismo resultado final.

### Por qué el healthcheck en Postgres

Sin `depends_on.condition: service_healthy`, Compose arranca ambos containers simultáneamente. Postgres tarda ~3 segundos en aceptar conexiones; el ETL fallaría. El healthcheck (`pg_isready`) corre cada 5 segundos dentro del container Postgres y sólo marca el servicio como "listo" cuando efectivamente acepta queries.

## Comandos útiles

```bash
# Construir la imagen sin levantar nada
docker compose build

# Correr sólo el ETL (postgres ya levantado)
docker compose up etl

# Ver logs de postgres
docker compose logs postgres

# Entrar al Postgres interactivamente
docker exec -it etl_postgres psql -U etl_user -d sales_db

# Eliminar todo incluyendo los datos persistidos
docker compose down -v
```

## Posibles extensiones

- Agregar dbt como un tercer servicio para transformar la tabla `sales` en un modelo dimensional (fact + dims)
- Reemplazar el CSV por una ingesta desde un bucket S3/GCS
- Convertir el job one-shot en un servicio recurrente con Airflow o cron
- Reemplazar el upsert manual por una librería de migraciones (Alembic, Flyway)

## Licencia

MIT
