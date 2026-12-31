"""Explicit PostgreSQL index rebuild. Run with python -m scripts.build_index_postgres."""

from itertools import islice

from apps.mcp_server.config.settings import Settings
from packages.fhir_index.loaders.package_loader import iter_resources
from packages.fhir_index.storage.postgres_store import (
    COLUMNS,
    get_connection,
    get_stats,
    init_schema,
)


def main():
    from psycopg2.extras import execute_values

    settings = Settings()
    resources = iter(iter_resources(settings))
    first_batch = list(islice(resources, 100))
    if not first_batch:
        raise ValueError("No FHIR definitions found; existing index was preserved")
    init_schema()
    columns = COLUMNS.split(", ")
    # DELETE and all inserts share one transaction: errors preserve the old index.
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM fhir_resources")
        batch = first_batch
        while batch:
            values = [
                tuple(r[column] for column in columns)
                + (" ".join(str(r.get(k) or "") for k in ("name", "title", "summary_text")),)
                for r in batch
            ]
            execute_values(
                cur,
                "INSERT INTO fhir_resources (canonical_url, name, title, type, fhir_version, package_name, package_version, resource_type, json_path, summary_text, json_payload, search_vector) VALUES %s",
                values,
                template="(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,to_tsvector('english',%s))",
            )
            batch = list(islice(resources, 100))
    print(f"Indexed {get_stats()['total']} definitions in PostgreSQL")


if __name__ == "__main__":
    main()
