"""Create the database table. Run from ai-service: python -m scripts.setup_db"""

from pathlib import Path

import psycopg

from app.config import get_settings

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def run_sql_files(database_url: str) -> list[str]:
    """Run every file in sql/ in name order, all in one transaction."""
    files = sorted(SQL_DIR.glob("*.sql"))
    with psycopg.connect(database_url, connect_timeout=10) as conn:
        for file in files:
            conn.execute(file.read_text(encoding="utf-8"))
    return [file.name for file in files]


if __name__ == "__main__":
    for name in run_sql_files(get_settings().database_url.get_secret_value()):
        print(f"Applied {name}")
