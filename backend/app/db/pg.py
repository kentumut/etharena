import asyncpg
import asyncio
import os

DB_CONFIG = {
    "user": os.environ.get("POSTGRES_USER", "postgres"),
    "password": os.environ.get("POSTGRES_PASSWORD", "postgres"),
    "database": os.environ.get("POSTGRES_DB", "viscon_db"),
    "host": os.environ.get("POSTGRES_HOST", "postgres"),
    "port": int(os.environ.get("POSTGRES_PORT", "5432")),
}

conn: asyncpg.Connection | None = None


async def init_pg_db() -> None:
    global conn
    if conn is None:
        conn = await asyncpg.connect(
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
        )


async def close_pg_db():
    global conn
    if conn is not None:
        await conn.close()
        conn = None
