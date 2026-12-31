import pytest

from packages.fhir_index.storage.sqlite_store import get_uscore_profile


class TestSqliteStore:
    def test_get_definition_by_name(self, indexed_db):
        from packages.fhir_index.storage.sqlite_store import get_definition_by_name

        meta, payload = get_definition_by_name("R4", "StructureDefinition", "Patient")
        assert meta["name"] == "Patient"
        assert meta["fhir_version"] == "R4"
        assert payload is not None

    def test_get_definition_not_found(self, indexed_db):
        from packages.fhir_index.storage.sqlite_store import get_definition_by_name

        meta, payload = get_definition_by_name("R4", "StructureDefinition", "NotExist")
        assert meta == {}
        assert payload is None

    def test_list_igs(self, indexed_db):
        from packages.fhir_index.storage.sqlite_store import list_igs

        result = list_igs()
        # Our test data doesn't have hl7.* or us.c* so could be empty
        assert isinstance(result, list)


class TestFts:
    def test_search_definitions(self, indexed_db):
        from packages.fhir_index.search.fts import search_definitions

        results = search_definitions("Patient")
        assert len(results) >= 1
        assert results[0]["name"] == "Patient"

    def test_search_definitions_no_results(self, indexed_db):
        from packages.fhir_index.search.fts import search_definitions

        results = search_definitions("xyznonexistent")
        assert results == []


def test_get_uscore_profile_returns_the_same_python_values_as_before(set_payload):
    """Pins existing behaviour: payload text parses to the same values and types."""
    set_payload(
        "USCorePatientProfile",
        '{"resourceType": "StructureDefinition", "n": 1, "f": 1.50, "t": true, "z": null,'
        ' "s": "Caf\\u00e9 \\ud83d\\ude00", "l": [1, 2.5, {}], "big": 9223372036854775807}',
    )
    parsed = get_uscore_profile("5.0.1", "us-core-patient")["json"]
    assert parsed == {
        "resourceType": "StructureDefinition",
        "n": 1,
        "f": 1.5,
        "t": True,
        "z": None,
        "s": "Café 😀",
        "l": [1, 2.5, {}],
        "big": 9223372036854775807,
    }
    assert [type(parsed[key]) for key in ("n", "f", "t", "z", "s", "l", "big")] == [
        int,
        float,
        bool,
        type(None),
        str,
        list,
        int,
    ]


@pytest.mark.parametrize("number", [2**64, 2**100, -(2**63) - 1])
def test_get_uscore_profile_keeps_integers_beyond_64_bits_exactly(set_payload, number):
    set_payload("USCorePatientProfile", f'{{"resourceType": "StructureDefinition", "v": {number}}}')
    value = get_uscore_profile("5.0.1", "us-core-patient")["json"]["v"]
    assert type(value) is int
    assert value == number


def test_get_uscore_profile_refuses_non_finite_numbers_and_lone_surrogates(
    set_payload, refused_payload
):
    """Pins existing behaviour: the previous store refused each of these."""
    set_payload("USCorePatientProfile", refused_payload)
    with pytest.raises(ValueError):
        get_uscore_profile("5.0.1", "us-core-patient")
