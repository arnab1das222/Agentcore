"""Database tools for the Database agent."""
import os
from strands import tool
from sqlalchemy import create_engine, text

_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        conn_str = os.getenv("DB_CONNECTION_STRING", "sqlite:///local.db")
        _engine = create_engine(conn_str)
    return _engine


@tool
def run_query(sql: str) -> list[dict]:
    """Execute a read-only SQL SELECT query and return results as a list of dicts."""
    if not sql.strip().upper().startswith("SELECT"):
        return [{"error": "Only SELECT queries are allowed via this tool."}]
    with _get_engine().connect() as conn:
        result = conn.execute(text(sql))
        rows = result.mappings().all()
        return [dict(row) for row in rows]


@tool
def list_tables() -> list[str]:
    """List all tables available in the connected database."""
    with _get_engine().connect() as conn:
        result = conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"))
        return [row[0] for row in result]


@tool
def describe_table(table_name: str) -> list[dict]:
    """Return column names and types for a given table."""
    sql = f"""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name = :table
        ORDER BY ordinal_position
    """
    with _get_engine().connect() as conn:
        result = conn.execute(text(sql), {"table": table_name})
        return [dict(row._mapping) for row in result]


@tool
def run_write(sql: str) -> str:
    """Execute an INSERT, UPDATE, or DELETE statement. Returns rows affected."""
    upper = sql.strip().upper()
    if upper.startswith("SELECT"):
        return "Use run_query for SELECT statements."
    with _get_engine().begin() as conn:
        result = conn.execute(text(sql))
        return f"{result.rowcount} row(s) affected."
