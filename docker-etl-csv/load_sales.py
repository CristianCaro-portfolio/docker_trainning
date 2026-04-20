import csv
import os
import sys
import psycopg2
from psycopg2.extras import execute_batch

# 1. Configuración desde variables de entorno (con defaults para dev local)
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "sales_db")
DB_USER = os.getenv("DB_USER", "etl_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "etl_password")
CSV_PATH = os.getenv("CSV_PATH", "data/sales.csv")

# 2. DDL - se ejecuta siempre (idempotente gracias a IF NOT EXISTS)
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS sales (
    order_id       INTEGER PRIMARY KEY,
    customer_name  TEXT NOT NULL,
    product        TEXT NOT NULL,
    quantity       INTEGER NOT NULL,
    unit_price     NUMERIC(10, 2) NOT NULL,
    order_date     DATE NOT NULL,
    loaded_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

# 3. Query de carga con ON CONFLICT para hacer el load idempotente
INSERT_SQL = """
INSERT INTO sales (order_id, customer_name, product, quantity, unit_price, order_date)
VALUES (%(order_id)s, %(customer_name)s, %(product)s, %(quantity)s, %(unit_price)s, %(order_date)s)
ON CONFLICT (order_id) DO UPDATE SET
    customer_name = EXCLUDED.customer_name,
    product       = EXCLUDED.product,
    quantity      = EXCLUDED.quantity,
    unit_price    = EXCLUDED.unit_price,
    order_date    = EXCLUDED.order_date,
    loaded_at     = CURRENT_TIMESTAMP;
"""

def main():
    print(f"[ETL] conectando a {DB_HOST}:{DB_PORT}/{DB_NAME} como {DB_USER}")

    # 4. Leer el CSV en memoria (OK para datasets chicos; streaming para grandes)
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"[ETL] leídas {len(rows)} filas de {CSV_PATH}")

    # 5. Tipar los campos — CSV devuelve todo string
    for r in rows:
        r["order_id"] = int(r["order_id"])
        r["quantity"] = int(r["quantity"])
        r["unit_price"] = float(r["unit_price"])

    # 6. Conectar, crear tabla si no existe, cargar, confirmar
    conn = psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASSWORD,
    )
    try:
        with conn, conn.cursor() as cur:
            cur.execute(CREATE_TABLE_SQL)
            execute_batch(cur, INSERT_SQL, rows, page_size=100)
            cur.execute("SELECT COUNT(*) FROM sales;")
            total = cur.fetchone()[0]
            print(f"[ETL] carga OK — la tabla sales tiene {total} filas")
    finally:
        conn.close()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[ETL] ERROR: {e}", file=sys.stderr)
        sys.exit(1)