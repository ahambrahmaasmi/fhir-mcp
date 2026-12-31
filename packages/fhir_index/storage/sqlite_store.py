"""Read-only SQLite access. Each operation owns and closes its connection."""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from packages.fhir_index.storage import lookup
from packages.shared.json_text import parse_json


@contextmanager
def get_connection():
    path = Path(os.environ.get("FHIR_MCP_INDEX_PATH", "data/index/fhir_index.sqlite"))
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _get(sql: str, params: tuple, core: str | None):
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return lookup.select_definition(rows, core)


def get_definition_by_name(version: str, kind: str, name: str):
    return _get(*lookup.by_release(version, kind, name))


def get_ig_definition(package_name: str, package_version: str, name: str):
    return _get(*lookup.by_package(package_name, package_version, name))


def list_igs():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT package_name, package_version, fhir_version FROM fhir_resources WHERE type='StructureDefinition' ORDER BY package_name, package_version"
        ).fetchall()
    return [dict(row) for row in rows]


def get_uscore_profile(uscore_version: str, profile_name: str):
    meta, payload = get_ig_definition("hl7.fhir.us.core", uscore_version, profile_name)
    if meta:
        meta["json"] = parse_json(payload)
    return meta
