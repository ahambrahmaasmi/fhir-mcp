"""Atomically build a SQLite index, leaving the previous index intact on failure."""

import os
import sqlite3
import tempfile
from pathlib import Path

from apps.mcp_server.config.settings import Settings
from packages.fhir_index.loaders.package_loader import iter_resources

SCHEMA = """
CREATE TABLE fhir_resources (
    id INTEGER PRIMARY KEY,
    canonical_url TEXT, name TEXT, title TEXT, type TEXT, fhir_version TEXT,
    package_name TEXT, package_version TEXT, resource_type TEXT, json_path TEXT,
    summary_text TEXT, json_payload TEXT
);
CREATE INDEX idx_fhir_definition ON fhir_resources(fhir_version, type, name);
CREATE INDEX idx_fhir_package ON fhir_resources(package_name, package_version, name);
CREATE VIRTUAL TABLE fhir_resources_fts USING fts5(
    canonical_url, name, title, type, fhir_version, package_name, package_version,
    resource_type, summary_text, content='fhir_resources', content_rowid='id'
);
"""
COLUMNS = (
    "canonical_url",
    "name",
    "title",
    "type",
    "fhir_version",
    "package_name",
    "package_version",
    "resource_type",
    "json_path",
    "summary_text",
    "json_payload",
)


def build_index(settings: Settings | None = None) -> int:
    settings = settings or Settings()
    destination = Path(settings.index_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=destination.parent, suffix=".sqlite")
    os.close(fd)
    conn = None
    try:
        conn = sqlite3.connect(temporary)
        conn.executescript(SCHEMA)
        # A generator plus executemany keeps memory bounded and uses one transaction.
        conn.executemany(
            "INSERT INTO fhir_resources (canonical_url, name, title, type, fhir_version, package_name, package_version, resource_type, json_path, summary_text, json_payload) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (tuple(record[column] for column in COLUMNS) for record in iter_resources(settings)),
        )
        conn.execute("INSERT INTO fhir_resources_fts(fhir_resources_fts) VALUES('rebuild')")
        count = conn.execute("SELECT COUNT(*) FROM fhir_resources").fetchone()[0]
        if count == 0:
            raise ValueError(
                "No FHIR definitions found; add packages or configure the fixture directory"
            )
        conn.commit()
        conn.execute("PRAGMA optimize")
        conn.close()
        conn = None
        os.chmod(temporary, 0o600)
        os.replace(temporary, destination)
        return count
    finally:
        if conn is not None:
            conn.close()
        Path(temporary).unlink(missing_ok=True)


def main():
    count = build_index()
    print(f"Indexed {count} definitions at {Settings().index_path}")


if __name__ == "__main__":
    main()
