from typing import Any

from pydantic import BaseModel

from packages.fhir_diff.diff import diff_structure_definitions
from packages.shared.tool import Tool


class DiffVersionsInput(BaseModel):
    resource_type: str
    v1: str
    v2: str


def diff_versions_handler(input: DiffVersionsInput) -> dict[str, Any]:
    """Compare StructureDefinitions across FHIR versions."""
    return diff_structure_definitions(input.resource_type, input.v1, input.v2)


diff_versions_tool = Tool(
    name="fhir.diff_versions",
    input_model=DiffVersionsInput,
    handler=diff_versions_handler,
)
