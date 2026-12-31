"""PostgreSQL connection pool."""

from psycopg import Connection
from psycopg_pool import ConnectionPool

CONNECT_TIMEOUT_SECONDS = 5


def _configure(conn: Connection) -> None:
    # pgvector lives in the "extensions" schema, as Supabase recommends.
    conn.execute("SET search_path TO public, extensions")
    conn.commit()


def create_pool(database_url: str) -> ConnectionPool:
    """Create a small pool. It is opened later, when the app starts."""
    return ConnectionPool(
        database_url,
        min_size=1,
        max_size=5,
        timeout=CONNECT_TIMEOUT_SECONDS,
        kwargs={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
        configure=_configure,
        # Replace connections that Supabase closed while we were idle.
        check=ConnectionPool.check_connection,
        open=False,
    )


def chunks_table_exists(pool: ConnectionPool) -> bool:
    with pool.connection() as conn:
        row = conn.execute("SELECT to_regclass('public.chunks') IS NOT NULL").fetchone()
    return bool(row and row[0])
