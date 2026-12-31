"""Backend dispatch without import-time environment snapshots."""

import os


def get_store():
    backend = os.environ.get("FHIR_MCP_STORAGE_BACKEND", "sqlite").lower()
    if backend in {"postgres", "postgresql"}:
        from packages.fhir_index.storage import postgres_store

        return postgres_store
    if backend != "sqlite":
        raise ValueError("FHIR_MCP_STORAGE_BACKEND must be sqlite or postgres")
    from packages.fhir_index.storage import sqlite_store

    return sqlite_store


def get_definition_by_name(version: str, kind: str, name: str):
    return get_store().get_definition_by_name(version, kind, name)


def get_ig_definition(package_name: str, package_version: str, name: str):
    return get_store().get_ig_definition(package_name, package_version, name)


def list_igs():
    return get_store().list_igs()


def get_uscore_profile(uscore_version: str, profile_name: str):
    return get_store().get_uscore_profile(uscore_version, profile_name)


def search_definitions(
    query: str,
    version: str | None = None,
    kind: str | None = None,
    ig: str | None = None,
    top_n: int = 10,
):
    store = get_store()
    if store.__name__.endswith("postgres_store"):
        return store.search_definitions(query, version, kind, ig, top_n)
    from packages.fhir_index.search.fts import search_definitions as sqlite_search

    return sqlite_search(query, version, kind, ig, top_n)
