from typing import Any

from pydantic import BaseModel

from packages.fhir_index.storage.store import get_definition_by_name
from packages.shared.json_text import parse_json
from packages.shared.tool import Tool


class FhirGetDefinitionInput(BaseModel):
    version: str
    kind: str
    name: str
    include_json: bool | None = False


def fhir_get_definition_handler(input: FhirGetDefinitionInput) -> dict[str, Any]:
    meta, payload = get_definition_by_name(input.version, input.kind, input.name)
    result = {"meta": meta}
    if input.include_json and payload:
        result["json"] = parse_json(payload)
    return result


fhir_get_definition_tool = Tool(
    name="fhir.get_definition",
    input_model=FhirGetDefinitionInput,
    handler=fhir_get_definition_handler,
)
