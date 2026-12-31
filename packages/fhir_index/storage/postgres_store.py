"""Pooled PostgreSQL storage; install the postgres extra to enable it."""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Any

from apps.mcp_server.config.settings import Settings
from packages.fhir_index.normalize.normalizers import normalize_fhir_version
from packages.fhir_index.storage import lookup
from packages.shared.json_text import parse_json

_connection_pool: Any = None
_pool_lock = threading.Lock()
COLUMNS = "canonical_url, name, title, type, fhir_version, package_name, package_version, resource_type, json_path, summary_text, json_payload"


def get_connection_pool():
    global _connection_pool
    with _pool_lock:
        if _connection_pool is None:
            try:
                from psycopg2.pool import ThreadedConnectionPool
            except ImportError as exc:
                raise ImportError(
                    "Install PostgreSQL support with: pip install 'fhir-mcp[postgres]'"
                ) from exc
            settings = Settings()
            password = settings.pg_password.get_secret_value()
            if not password:
                raise ValueError("FHIR_MCP_PG_PASSWORD is required for PostgreSQL")
            _connection_pool = ThreadedConnectionPool(
                minconn=1,
                maxconn=10,
                host=settings.pg_host,
                port=settings.pg_port,
                database=settings.pg_database,
                user=settings.pg_user,
                password=password,
                connect_timeout=10,
                options="-c statement_timeout=10000",
            )
    return _connection_pool


@contextmanager
def get_connection():
    connection_pool = get_connection_pool()
    conn = connection_pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        connection_pool.putconn(conn)


def init_schema():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS fhir_resources (
                id SERIAL PRIMARY KEY,
                canonical_url TEXT, name TEXT, title TEXT, type TEXT, fhir_version TEXT,
                package_name TEXT, package_version TEXT, resource_type TEXT, json_path TEXT,
                summary_text TEXT, json_payload TEXT, search_vector TSVECTOR
            );
            CREATE INDEX IF NOT EXISTS idx_fhir_definition ON fhir_resources(fhir_version, type, name);
            CREATE INDEX IF NOT EXISTS idx_fhir_package ON fhir_resources(package_name, package_version, name);
            CREATE INDEX IF NOT EXISTS idx_fhir_resources_search ON fhir_resources USING GIN(search_vector);
        """)


def clear_all():
    """Explicit index rebuild operation; never exposed as an MCP tool."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE fhir_resources RESTART IDENTITY")


def insert_resources_batch(resources: list[dict[str, Any]]):
    from psycopg2.extras import execute_values

    columns = COLUMNS.split(", ")
    values = [
        tuple(resource.get(column, "") for column in columns)
        + (" ".join(str(resource.get(k) or "") for k in ("name", "title", "summary_text")),)
        for resource in resources
    ]
    with get_connection() as conn, conn.cursor() as cur:
        execute_values(
            cur,
            "INSERT INTO fhir_resources (canonical_url, name, title, type, fhir_version, package_name, package_version, resource_type, json_path, summary_text, json_payload, search_vector) VALUES %s",
            values,
            template="(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,to_tsvector('english',%s))",
            page_size=100,
        )


def _get(sql: str, params: tuple, core: str | None):
    from psycopg2.extras import RealDictCursor

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql.replace("?", "%s"), params)
        rows = cur.fetchall()
    return lookup.select_definition(rows, core)


def get_definition_by_name(version: str, kind: str, name: str):
    return _get(*lookup.by_release(version, kind, name))


def get_ig_definition(package_name: str, package_version: str, name: str):
    return _get(*lookup.by_package(package_name, package_version, name))


def get_uscore_profile(uscore_version: str, profile_name: str):
    meta, payload = get_ig_definition("hl7.fhir.us.core", uscore_version, profile_name)
    if meta:
        meta["json"] = parse_json(payload)
    return meta


def list_igs():
    from psycopg2.extras import RealDictCursor

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT DISTINCT package_name, package_version, fhir_version FROM fhir_resources WHERE type='StructureDefinition' ORDER BY package_name, package_version"
        )
        return [dict(row) for row in cur.fetchall()]


def search_definitions(
    query: str,
    version: str | None = None,
    kind: str | None = None,
    ig: str | None = None,
    top_n: int = 10,
):
    from psycopg2.extras import RealDictCursor

    if not 1 <= top_n <= 100 or len(query) > 1000:
        raise ValueError("Search requires top_n between 1 and 100 and query up to 1000 characters")
    conditions = ["search_vector @@ plainto_tsquery('english', %s)"]
    params: list[str | int] = [query]
    for column, value in (
        ("fhir_version", normalize_fhir_version(version) if version else None),
        ("type", kind),
        ("package_name", ig),
    ):
        if value:
            conditions.append(f"{column}=%s")
            params.append(value)
    sql = (
        "SELECT canonical_url, name, title, type, fhir_version, package_name, package_version, resource_type, summary_text FROM fhir_resources WHERE "  # nosec B608
        + " AND ".join(conditions)
        + " ORDER BY ts_rank(search_vector, plainto_tsquery('english', %s)) DESC, name, canonical_url LIMIT %s"
    )
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, params + [query, top_n])
        return [dict(row) for row in cur.fetchall()]


def get_stats():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT type, COUNT(*) FROM fhir_resources GROUP BY type ORDER BY type")
        by_type = dict(cur.fetchall())
    return {"by_type": by_type, "total": sum(by_type.values())}
