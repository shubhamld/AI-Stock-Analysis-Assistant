from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver
from app.config import settings

pool = ConnectionPool(
    conninfo=settings.database_url,
    max_size=20,
    kwargs={
        "autocommit": True,
        "row_factory": dict_row,
    },
)

checkpointer = PostgresSaver(pool)
