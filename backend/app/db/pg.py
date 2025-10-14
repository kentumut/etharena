import asyncpg
import os
from logging import getLogger

_logger = getLogger(__name__)

DB_CONFIG = {
    "user": os.environ.get("POSTGRES_USER", "postgres"),
    "password": os.environ.get("POSTGRES_PASSWORD", "postgres"),
    "database": os.environ.get("POSTGRES_DB", "viscon_db"),
    "host": os.environ.get("POSTGRES_HOST", "postgres"),
    "port": int(os.environ.get("POSTGRES_PORT", "5432")),
}

pool: asyncpg.Pool | None = None


async def init_pg_db() -> None:
    global pool
    if pool is None:
        try:
            _logger.info("Initializing PostgreSQL database...")
            _logger.info(
                f"Attempting to connect to PostgreSQL at {DB_CONFIG['host']}:{DB_CONFIG['port']}"
            )
            _logger.info(
                f"Database: {DB_CONFIG['database']}, User: {DB_CONFIG['user']}"
            )

            pool = await asyncpg.create_pool(
                user=DB_CONFIG["user"],
                password=DB_CONFIG["password"],
                database=DB_CONFIG["database"],
                host=DB_CONFIG["host"],
                port=DB_CONFIG["port"],
                min_size=2,
                max_size=10,
                command_timeout=60,
            )

            _logger.info("PostgreSQL connection pool established successfully")

            # Create tables if they don't exist using a connection from the pool
            async with pool.acquire() as conn:
                # Create tables if they don't exist
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS answers (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        value TEXT NOT NULL,
                        question_id UUID NOT NULL,
                        user_id TEXT NOT NULL,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    )
                """)

                _logger.info("Answers table created/verified")

                # Create index on user_id for faster queries
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_answers_user_id ON answers(user_id)
                """)

                # Create index on question_id for faster queries
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_answers_question_id ON answers(question_id)
                """)

                _logger.info("Database indexes created/verified")

            _logger.info("PostgreSQL initialization completed successfully")

        except Exception as e:
            _logger.error(
                f"Failed to initialize PostgreSQL: {type(e).__name__}: {str(e)}"
            )
            pool = None
            raise


async def close_pg_db():
    global pool
    if pool is not None:
        await pool.close()
        pool = None


def get_pool() -> asyncpg.Pool:
    """Get the database connection pool. Raises an exception if not initialized."""
    if pool is None:
        raise RuntimeError("Database pool not initialized")
    return pool
