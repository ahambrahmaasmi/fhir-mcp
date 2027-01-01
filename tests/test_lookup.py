"""Check the public lookup contract on both database implementations."""

import json
import os
from pathlib import Path

import pytest

from packages.fhir_diff.diff import diff_structure_definitions
from packages.fhir_index.storage import postgres_store, sqlite_store
from scripts.build_index import build_index
from scripts.build_index_postgres import main as build_postgres


@pytest.fixture(params=["sqlite", "postgres"])
def backend(request, indexed_db, monkeypatch):
    if request.param == "postgres":
        if os.environ.get("FHIR_MCP_TEST_POSTGRES") != "1":
            pytest.skip("requires disposable PostgreSQL database")
        monkeypatch.setenv("FHIR_MCP_STORAGE_BACKEND", "postgres")
        build_postgres()
        return postgres_store, build_postgres
    return sqlite_store, build_index


def test_lookup_metadata_and_literal_suffix(backend):
    store, _ = backend
    meta, _ = store.get_definition_by_name("R4", "StructureDefinition", "Patient")
    assert meta["package_name"] == "hl7.fhir.r4.core"
    assert "json_path" not in meta
    assert "json_path" not in store.get_uscore_profile("5.0.1", "us-core-patient")
    for suffix in ("%", "P_tient", "Pat%", "PatIent"):
        assert store.get_definition_by_name("R4", "StructureDefinition", suffix) == ({}, None)
    assert store.get_uscore_profile("5.0.1", "us-core-pat_ent") == {}
    with pytest.raises(ValueError, match="ig://"):
        store.get_definition_by_name("R4", "StructureDefinition", "us-core-patient")
    assert store.get_ig_definition("hl7.fhir.us.core", "5.0.1", "us-core-patient")[1]


def test_core_precedence_and_diff(backend):
    store, rebuild = backend
    directory = Path(os.environ["FHIR_MCP_PACKAGES_DIR"])
    for package_name, version in [("a.guide", "4.0.1"), ("hl7.fhir.r5.core", "5.0.0")]:
        package = directory / package_name
        package.mkdir()
        (package / "package.json").write_text(
            json.dumps({"name": package_name, "version": version, "fhirVersion": version})
        )
        (package / "Patient.json").write_text(
            json.dumps(
                {
                    "resourceType": "StructureDefinition",
                    "name": "Patient",
                    "url": "https://example.org/StructureDefinition/Patient",
                }
            )
        )
    rebuild()
    meta, _ = store.get_definition_by_name("4.0.1", "StructureDefinition", "Patient")
    assert meta["package_name"] == "hl7.fhir.r4.core"
    diff = diff_structure_definitions("Patient", "R4", "R5")["meta_diff"]
    assert "fhir_version" in diff
    assert "json_path" not in diff


def test_package_isolation_and_failed_rebuild(backend):
    store, rebuild = backend
    directory = Path(os.environ["FHIR_MCP_PACKAGES_DIR"])
    (directory / "core").rename(directory.parent / "removed")
    rebuild()
    assert store.get_definition_by_name("R4", "StructureDefinition", "Patient") == ({}, None)
    assert all(ig["package_name"] != "demo.fhir.r4" for ig in store.list_igs())
    for version in ("5.0.1", "6.1.0"):
        (directory / version / "package/StructureDefinition-us-core-patient.json").unlink()
    with pytest.raises(ValueError, match="No FHIR definitions"):
        rebuild()
    assert store.get_uscore_profile("5.0.1", "us-core-patient")


def test_demo_only_on_first_run(indexed_db, monkeypatch):
    monkeypatch.delenv("FHIR_MCP_PACKAGES_DIR")
    monkeypatch.chdir(indexed_db.parent)
    assert build_index() == 3
    meta, payload = sqlite_store.get_definition_by_name("R4", "StructureDefinition", "Patient")
    assert meta["package_name"] == "demo.fhir.r4"
    assert "demo" in meta["title"].lower()
    assert json.loads(payload)["url"] == "https://example.org/fhir/StructureDefinition/Patient"
    before = indexed_db.read_bytes()
    monkeypatch.setenv("FHIR_MCP_PACKAGES_DIR", str(indexed_db.parent / "missing"))
    with pytest.raises(ValueError):
        build_index()
    assert indexed_db.read_bytes() == before
