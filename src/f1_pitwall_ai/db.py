import psycopg
from psycopg.rows import dict_row

DB_URL = "postgresql://f1:f1pass@localhost:5432/pitwall"


def query(sql: str, params: tuple = ()) -> list[dict]:
    """SQL chalao aur rows ko dictionaries ki list mein lautao."""
    with psycopg.connect(DB_URL, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
