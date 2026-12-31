"""Integration test against an explicitly enabled, disposable PostgreSQL database."""

import os

import pytest

from apps.mcp_server.config.settings import Settings
from packages.fhir_index.storage import postgres_store
from scripts.build_index_postgres import main

pytestmark = pytest.mark.skipif(
    os.environ.get("FHIR_MCP_TEST_POSTGRES") != "1",
    reason="requires disposable PostgreSQL database",
)


def test_postgres_rebuild_and_queries(indexed_db, monkeypatch):
    monkeypatch.setenv("FHIR_MCP_STORAGE_BACKEND", "postgres")
    main()
    assert postgres_store.get_stats()["total"] == 5
    meta, payload = postgres_store.get_definition_by_name("4.0.1", "StructureDefinition", "Patient")
    assert meta["name"] == "Patient"
    assert payload
    assert (
        postgres_store.search_definitions("patient", version="R4", ig="hl7.fhir.r4.core")[0]["name"]
        == "Patient"
    )
    assert (
        postgres_store.get_uscore_profile("5.0.1", "us-core-patient")["package_version"] == "5.0.1"
    )
    assert (
        postgres_store.get_uscore_profile("6.1.0", "us-core-patient")["package_version"] == "6.1.0"
    )
    assert postgres_store.get_uscore_profile("99.0.0", "us-core-patient") == {}
    assert "json_path" not in meta
    assert "json_path" not in postgres_store.get_uscore_profile("5.0.1", "us-core-patient")
    main()
    assert postgres_store.get_stats()["total"] == 5
    # A failed rebuild rolls back deletion and prior inserts.
    import scripts.build_index_postgres as builder

    def fail_after_first_batch(settings):
        for _ in range(101):
            yield {"name": "broken"}
        raise ValueError("unreadable package")

    monkeypatch.setattr(builder, "iter_resources", fail_after_first_batch)
    with pytest.raises(KeyError):
        builder.main()
    assert postgres_store.get_stats()["total"] == 5
    assert Settings().pg_password.get_secret_value()


@pytest.fixture
def postgres_index(indexed_db, monkeypatch):
    monkeypatch.setenv("FHIR_MCP_STORAGE_BACKEND", "postgres")
    main()


def set_postgres_payload(name, payload):
    with postgres_store.get_connection() as conn, conn.cursor() as cur:
        cur.execute("UPDATE fhir_resources SET json_payload = %s WHERE name = %s", (payload, name))
        assert cur.rowcount, f"no indexed definition named {name}"


def test_postgres_uscore_profile_returns_the_same_python_values_as_before(postgres_index):
    """Pins existing behaviour: payload text parses to the same values and types."""
    set_postgres_payload(
        "USCorePatientProfile",
        '{"resourceType": "StructureDefinition", "n": 1, "f": 1.50, "t": true, "z": null,'
        ' "s": "Caf\\u00e9 \\ud83d\\ude00", "l": [1, 2.5, {}]}',
    )
    parsed = postgres_store.get_uscore_profile("5.0.1", "us-core-patient")["json"]
    assert parsed == {
        "resourceType": "StructureDefinition",
        "n": 1,
        "f": 1.5,
        "t": True,
        "z": None,
        "s": "Café 😀",
        "l": [1, 2.5, {}],
    }
    assert [type(parsed[key]) for key in ("n", "f", "t", "z", "s", "l")] == [
        int,
        float,
        bool,
        type(None),
        str,
        list,
    ]


def test_postgres_uscore_profile_keeps_integers_beyond_64_bits_exactly(postgres_index):
    set_postgres_payload(
        "USCorePatientProfile", '{"resourceType": "StructureDefinition", "v": 18446744073709551616}'
    )
    value = postgres_store.get_uscore_profile("5.0.1", "us-core-patient")["json"]["v"]
    assert type(value) is int
    assert value == 2**64


def test_postgres_uscore_profile_refuses_non_finite_numbers_and_lone_surrogates(
    postgres_index, refused_payload
):
    """Pins existing behaviour: the previous store refused each of these."""
    set_postgres_payload("USCorePatientProfile", refused_payload)
    with pytest.raises(ValueError):
        postgres_store.get_uscore_profile("5.0.1", "us-core-patient")
