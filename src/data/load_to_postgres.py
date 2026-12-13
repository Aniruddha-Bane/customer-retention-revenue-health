"""
Load data/processed/transactions_clean.csv into PostgreSQL.

    python -m src.data.load_to_postgres

Credentials come from a local .env file (copy .env.example -> .env and fill in).
The password is never printed or stored in code.

Steps: create database if missing -> run sql/schema.sql -> bulk COPY the CSV
(COPY is PostgreSQL's fast bulk loader: ~1M rows in seconds vs minutes with INSERTs).
"""
import os

import psycopg
from dotenv import load_dotenv

from src.config import settings as cfg

COLUMNS = ("invoice, stock_code, description, quantity, invoice_date, unit_price, "
           "customer_id, country, is_cancellation, has_customer, line_revenue")


def conn_args(dbname):
    return dict(host=os.getenv("PGHOST", "localhost"), port=os.getenv("PGPORT", "5432"),
                user=os.getenv("PGUSER", "postgres"), password=os.getenv("PGPASSWORD"), dbname=dbname)


def main():
    load_dotenv(cfg.ROOT / ".env")
    db = os.getenv("PGDATABASE", "retail_retention")
    if not os.getenv("PGPASSWORD"):
        raise SystemExit("PGPASSWORD missing: create .env from .env.example first.")

    # 1. Create the database if it does not exist (CREATE DATABASE needs autocommit)
    with psycopg.connect(**conn_args("postgres"), autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db,)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{db}"')
            print(f"Created database {db}")

    # 2. Schema + 3. bulk load
    with psycopg.connect(**conn_args(db)) as conn:
        conn.execute((cfg.ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
        csv_path = cfg.DATA_PROCESSED / "transactions_clean.csv"
        with conn.cursor() as cur, open(csv_path, "rb") as f:
            with cur.copy(f"COPY transactions ({COLUMNS}) FROM STDIN WITH (FORMAT csv, HEADER true)") as copy:
                while chunk := f.read(1 << 20):
                    copy.write(chunk)
        n = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        conn.execute("ANALYZE transactions")
    print(f"Loaded {n:,} rows into {db}.transactions")


if __name__ == "__main__":
    main()
