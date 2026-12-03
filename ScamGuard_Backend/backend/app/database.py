from pathlib import Path

import psycopg
from psycopg.rows import dict_row


def connect(database_url):
    return psycopg.connect(
        database_url,
        row_factory=dict_row,
        connect_timeout=5,
        options="-c statement_timeout=10000",
    )


def initialize_database(database_url):
    schema = Path(__file__).resolve().parents[2] / "database" / "init.sql"
    with connect(database_url) as conn:
        # Chỉ một tiến trình khởi tạo schema tại một thời điểm.
        conn.execute("SELECT pg_advisory_xact_lock(73920158)")
        conn.execute(schema.read_text(encoding="utf-8"))
