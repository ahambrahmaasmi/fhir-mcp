import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from packages.uri_scheme.format import format_fhir_uri, format_ig_uri, format_uscore_uri
from packages.uri_scheme.parse import parse_uri


class TestUriParsing:
    def test_parse_fhir_uri(self):
        uri = "fhir://R4/StructureDefinition/Patient"
        result = parse_uri(uri)
        assert result is not None
        assert result["scheme"] == "fhir"
        assert result["version"] == "R4"
        assert result["name"] == "Patient"

    def test_parse_ig_uri(self):
        uri = "ig://hl7.fhir.us.core/StructureDefinition/us-core-patient"
        result = parse_uri(uri)
        assert result is not None
        assert result["scheme"] == "ig"
        assert result["version"] == "hl7.fhir.us.core"
        assert result["name"] == "us-core-patient"

    def test_parse_uscore_uri(self):
        uri = "uscore://5.0.1/StructureDefinition/us-core-patient"
        result = parse_uri(uri)
        assert result is not None
        assert result["scheme"] == "uscore"
        assert result["version"] == "5.0.1"
        assert result["name"] == "us-core-patient"

    def test_parse_invalid_uri(self):
        result = parse_uri("not-a-valid-uri")
        assert result is None


class TestUriFormatting:
    def test_format_fhir_uri(self):
        uri = format_fhir_uri("R4", "Patient")
        assert uri == "fhir://R4/StructureDefinition/Patient"

    def test_format_ig_uri(self):
        uri = format_ig_uri("hl7.fhir.us.core", "5.0.1", "us-core-patient")
        assert uri == "ig://hl7.fhir.us.core/5.0.1/StructureDefinition/us-core-patient"

    def test_format_uscore_uri(self):
        uri = format_uscore_uri("5.0.1", "us-core-patient")
        assert uri == "uscore://5.0.1/StructureDefinition/us-core-patient"
