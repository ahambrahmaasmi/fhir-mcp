"""Wait for the configured database, without logging its credentials."""

import time

from packages.fhir_index.storage.postgres_store import get_connection


def main():
    for attempt in range(30):
        try:
            with get_connection() as connection, connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            return
        except Exception:
            if attempt == 29:
                raise RuntimeError("PostgreSQL did not become ready") from None
            time.sleep(2)


if __name__ == "__main__":
    main()
