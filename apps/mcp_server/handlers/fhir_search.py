from typing import Any

from pydantic import BaseModel, Field

from packages.fhir_index.storage.store import search_definitions
from packages.shared.tool import Tool


class FhirSearchInput(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    version: str | None = None
    kind: str | None = None
    ig: str | None = None
    top_n: int = Field(default=10, ge=1, le=100)


def fhir_search_handler(input: FhirSearchInput) -> list[dict[str, Any]]:
    return search_definitions(
        query=input.query,
        version=input.version,
        kind=input.kind,
        ig=input.ig,
        top_n=input.top_n,
    )


fhir_search_tool = Tool(
    name="fhir.search",
    input_model=FhirSearchInput,
    handler=fhir_search_handler,
)
