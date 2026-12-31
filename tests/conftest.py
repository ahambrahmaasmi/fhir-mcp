"""Each test uses its own index and environment; never touches a user's database."""

import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from apps.mcp_server.config.settings import Settings
from scripts.build_index import build_index


@pytest.fixture
def indexed_db(tmp_path, monkeypatch):
    fixtures = Path(__file__).resolve().parents[1] / "data/fixtures"
    packages = tmp_path / "packages"
    # Model three external core definitions alongside two profiles without demo fallback.
    core = packages / "core"
    shutil.copytree(fixtures / "demo.fhir.r4", core)
    (core / "package.json").write_text(
        json.dumps({"name": "hl7.fhir.r4.core", "version": "4.0.1", "fhirVersion": "4.0.1"})
    )
    for version in ("5.0.1", "6.1.0"):
        package = packages / version / "package"
        package.mkdir(parents=True)
        (package / "package.json").write_text(
            json.dumps({"name": "hl7.fhir.us.core", "version": version, "fhirVersions": ["4.0.1"]})
        )
        (package / "StructureDefinition-us-core-patient.json").write_text(
            json.dumps(
                {
                    "resourceType": "StructureDefinition",
                    "name": "USCorePatientProfile",
                    "url": "http://hl7.org/fhir/us/core/StructureDefinition/us-core-patient",
                    "type": "Patient",
                    "description": "US Core patient",
                    "version": version,
                }
            )
        )
    db_path = tmp_path / "index.sqlite"
    monkeypatch.setenv("FHIR_MCP_INDEX_PATH", str(db_path))
    monkeypatch.setenv("FHIR_MCP_STORAGE_BACKEND", "sqlite")
    monkeypatch.setenv("FHIR_MCP_PACKAGES_DIR", str(packages))
    monkeypatch.setenv("FHIR_MCP_FIXTURES_DIR", str(fixtures))
    build_index(Settings())
    return db_path


@pytest.fixture
def set_payload(indexed_db):
    """Replace the stored JSON text of an indexed definition, as an untrusted package could."""

    def replace(name: str, payload: str) -> None:
        with closing(sqlite3.connect(indexed_db)) as conn, conn:
            changed = conn.execute(
                "UPDATE fhir_resources SET json_payload = ? WHERE name = ?", (payload, name)
            ).rowcount
        assert changed, f"no indexed definition named {name}"

    return replace


REFUSED_JSON = {
    "nan": '{"resourceType": "StructureDefinition", "v": NaN}',
    "infinity": '{"resourceType": "StructureDefinition", "v": Infinity}',
    "negative-infinity": '{"resourceType": "StructureDefinition", "v": -Infinity}',
    "number-overflowing-to-infinity": '{"resourceType": "StructureDefinition", "v": 1e999}',
    "lone-high-surrogate": '{"resourceType": "StructureDefinition", "v": "\\ud800"}',
    "lone-low-surrogate": '{"resourceType": "StructureDefinition", "v": "\\ude00"}',
    "reversed-surrogate-pair": '{"resourceType": "StructureDefinition", "v": "\\ude00\\ud83d"}',
    "lone-surrogate-in-key": '{"resourceType": "StructureDefinition", "\\ud800": 1}',
    # A duplicate key keeps its last value, so a parser that checks only the parsed value
    # never sees the refused token in an earlier one.
    "nan-in-an-overwritten-duplicate-key": '{"v": NaN, "v": 2}',
    "infinity-in-an-overwritten-duplicate-key": '{"v": 1, "v": Infinity, "v": 2}',
    "negative-infinity-in-an-overwritten-nested-value": '{"a": {"v": -Infinity}, "a": 1}',
    "overflowing-number-in-an-overwritten-duplicate-key": '{"v": 1e999, "v": 2}',
    "lone-surrogate-in-an-overwritten-duplicate-key": '{"v": "\\ud800", "v": 2}',
}


@pytest.fixture(params=REFUSED_JSON.values(), ids=REFUSED_JSON.keys())
def refused_json(request):
    """JSON text the previous parser refused: it must stay refused, never passed on."""
    return request.param


# The paths that hand stored text to parse_json get one refused input of each kind: the full
# set above is tested on parse_json itself.
REFUSED_PAYLOADS = {kind: REFUSED_JSON[kind] for kind in ("nan", "lone-high-surrogate")}


@pytest.fixture(params=REFUSED_PAYLOADS.values(), ids=REFUSED_PAYLOADS.keys())
def refused_payload(request):
    """A stored payload the previous parser refused, one of each kind."""
    return request.param
