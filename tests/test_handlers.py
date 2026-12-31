import pytest


class TestFhirGetDefinitionHandler:
    def test_handler_returns_meta(self, indexed_db):
        from apps.mcp_server.handlers.fhir_get_definition import (
            FhirGetDefinitionInput,
            fhir_get_definition_handler,
        )

        input_data = FhirGetDefinitionInput(
            version="R4", kind="StructureDefinition", name="Patient"
        )
        result = fhir_get_definition_handler(input_data)
        assert "meta" in result
        assert result["meta"]["name"] == "Patient"

    def test_handler_with_json(self, indexed_db):
        from apps.mcp_server.handlers.fhir_get_definition import (
            FhirGetDefinitionInput,
            fhir_get_definition_handler,
        )

        input_data = FhirGetDefinitionInput(
            version="R4", kind="StructureDefinition", name="Patient", include_json=True
        )
        result = fhir_get_definition_handler(input_data)
        assert "json" in result
        assert result["json"]["resourceType"] == "StructureDefinition"

    def test_handler_not_found(self, indexed_db):
        from apps.mcp_server.handlers.fhir_get_definition import (
            FhirGetDefinitionInput,
            fhir_get_definition_handler,
        )

        input_data = FhirGetDefinitionInput(
            version="R4", kind="StructureDefinition", name="NotExist"
        )
        result = fhir_get_definition_handler(input_data)
        assert result["meta"] == {}

    def test_handler_keeps_integers_beyond_64_bits_exactly(self, set_payload):
        from apps.mcp_server.handlers.fhir_get_definition import (
            FhirGetDefinitionInput,
            fhir_get_definition_handler,
        )

        set_payload("Patient", '{"resourceType": "StructureDefinition", "v": 18446744073709551616}')
        input_data = FhirGetDefinitionInput(
            version="R4", kind="StructureDefinition", name="Patient", include_json=True
        )
        value = fhir_get_definition_handler(input_data)["json"]["v"]
        assert type(value) is int
        assert value == 2**64

    def test_handler_refuses_non_finite_numbers_and_lone_surrogates(
        self, set_payload, refused_payload
    ):
        """Pins existing behaviour: the previous handler refused each of these."""
        from apps.mcp_server.handlers.fhir_get_definition import (
            FhirGetDefinitionInput,
            fhir_get_definition_handler,
        )

        set_payload("Patient", refused_payload)
        input_data = FhirGetDefinitionInput(
            version="R4", kind="StructureDefinition", name="Patient", include_json=True
        )
        with pytest.raises(ValueError):
            fhir_get_definition_handler(input_data)

    def test_handler_does_not_parse_the_payload_without_include_json(self, set_payload):
        """Pins existing behaviour: the metadata is returned even when the payload is refused."""
        from apps.mcp_server.handlers.fhir_get_definition import (
            FhirGetDefinitionInput,
            fhir_get_definition_handler,
        )

        set_payload("Patient", '{"resourceType": "StructureDefinition", "v": NaN}')
        input_data = FhirGetDefinitionInput(
            version="R4", kind="StructureDefinition", name="Patient"
        )
        result = fhir_get_definition_handler(input_data)
        assert result["meta"]["name"] == "Patient"
        assert "json" not in result
