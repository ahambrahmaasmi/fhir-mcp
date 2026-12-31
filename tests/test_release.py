import json

import pytest
from pydantic import ValidationError

from apps.mcp_server.config.settings import Settings
from apps.mcp_server.handlers.fhir_search import FhirSearchInput
from packages.fhir_index.search.fts import search_definitions
from packages.fhir_index.storage import sqlite_store
from packages.shared.cache import read_cache, write_cache
from packages.uri_scheme.format import format_ig_uri
from packages.uri_scheme.parse import parse_uri
from scripts.build_index import build_index


def test_uscore_uses_package_version(indexed_db):
    for version in ("5.0.1", "6.1.0"):
        result = sqlite_store.get_uscore_profile(version, "us-core-patient")
        assert result["package_version"] == version
        assert result["json"]["version"] == version
    assert sqlite_store.get_uscore_profile("99.0.0", "us-core-patient") == {}


def test_search_handles_literal_punctuation_and_bounds(indexed_db):
    assert search_definitions('Patient"')[0]["name"] == "Patient"
    assert search_definitions('" OR * -') == []
    assert search_definitions('"') == []
    assert search_definitions("patient", version="4.0.1", ig="hl7.fhir.r4.core")
    assert search_definitions("patient", ig="hl7%") == []
    with pytest.raises(ValidationError):
        FhirSearchInput(query="Patient", top_n=-1)
    with pytest.raises(ValidationError):
        FhirSearchInput(query="Patient", top_n=101)
    with pytest.raises(ValueError):
        search_definitions("Patient", top_n=-1)


def test_readonly_database(indexed_db):
    import sqlite3

    with sqlite_store.get_connection() as conn, pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM fhir_resources")


def test_rebuild_preserves_previous_index_on_failure(indexed_db, tmp_path):
    before = indexed_db.read_bytes()
    with pytest.raises(ValueError):
        build_index(
            Settings(packages_dir=str(tmp_path / "missing"), fixtures_dir=str(tmp_path / "missing"))
        )
    assert indexed_db.read_bytes() == before


def test_index_idempotent(indexed_db):
    count = build_index()
    assert count == build_index() == 5
    assert len(search_definitions("patient", top_n=100)) == 3


def test_ig_uri_roundtrip():
    uri = format_ig_uri("hl7.fhir.us.core", "5.0.1", "us-core-patient")
    assert parse_uri(uri) == {
        "scheme": "ig",
        "ig_name": "hl7.fhir.us.core",
        "version": "5.0.1",
        "name": "us-core-patient",
    }


def test_cache_keys_cannot_escape_directory(tmp_path, monkeypatch):
    directory = tmp_path / "cache"
    monkeypatch.setenv("FHIR_MCP_CACHE_DIR", str(directory))
    write_cache("../escape", {"value": 42})
    assert read_cache("../escape") == {"value": 42}
    assert not (tmp_path / "escape.json").exists()
    assert len(list(directory.iterdir())) == 1
    json.loads(next(directory.iterdir()).read_text())


@pytest.fixture
def cache_dir(tmp_path, monkeypatch):
    directory = tmp_path / "cache"
    monkeypatch.setenv("FHIR_MCP_CACHE_DIR", str(directory))
    return directory


def only_cache_file(directory):
    (path,) = directory.iterdir()
    return path


COMPACT_UTF8_CACHE_FILE = (
    b'{"name":"Caf\xc3\xa9 \xf0\x9f\x98\x80","items":[1,2.5,true,null],"empty":{}}'
)
COMPACT_UTF8_CACHE_VALUE = {"name": "Café 😀", "items": [1, 2.5, True, None], "empty": {}}


def test_write_cache_writes_compact_utf8_json(cache_dir):
    """Pins existing behaviour: the bytes match what the previous writer produced."""
    write_cache("key", COMPACT_UTF8_CACHE_VALUE)
    assert only_cache_file(cache_dir).read_bytes() == COMPACT_UTF8_CACHE_FILE


def test_read_cache_reads_a_file_written_by_the_previous_release(cache_dir):
    """Pins existing behaviour: reads the compact UTF-8 bytes the previous writer produced."""
    write_cache("key", {})
    only_cache_file(cache_dir).write_bytes(COMPACT_UTF8_CACHE_FILE)
    assert read_cache("key") == COMPACT_UTF8_CACHE_VALUE


def test_read_cache_returns_none_for_a_key_never_written(cache_dir):
    """Pins existing behaviour."""
    assert read_cache("never written") is None


def test_cache_round_trips_integers_beyond_64_bits(cache_dir):
    write_cache("key", {"v": 2**64})
    assert only_cache_file(cache_dir).read_bytes() == b'{"v":18446744073709551616}'
    value = read_cache("key")["v"]
    assert type(value) is int
    assert value == 2**64


def test_read_cache_refuses_non_finite_numbers_and_lone_surrogates(cache_dir, refused_payload):
    """Pins existing behaviour: the previous reader refused each of these."""
    write_cache("key", {})
    only_cache_file(cache_dir).write_bytes(refused_payload.encode("ascii"))
    with pytest.raises(ValueError):
        read_cache("key")


def test_read_cache_refuses_bytes_that_are_not_utf8(cache_dir):
    """Pins existing behaviour: the previous reader refused them."""
    write_cache("key", {})
    only_cache_file(cache_dir).write_bytes(b'{"v":"\xff"}')
    with pytest.raises(ValueError):
        read_cache("key")


@pytest.mark.parametrize("number", [float("nan"), float("inf"), float("-inf")])
def test_write_cache_refuses_non_finite_numbers_and_leaves_no_file(cache_dir, number):
    """The previous writer stored them as null, which silently changed the value."""
    with pytest.raises(ValueError):
        write_cache("key", {"v": number})
    assert list(cache_dir.iterdir()) == []


def test_write_cache_refuses_a_lone_surrogate_and_leaves_no_file(cache_dir):
    """The previous writer raised a TypeError."""
    with pytest.raises(UnicodeEncodeError):
        write_cache("key", {"v": "\ud800"})
    assert list(cache_dir.iterdir()) == []
