from typing import Any

from pydantic import BaseModel

from packages.fhir_index.storage.store import get_uscore_profile
from packages.shared.tool import Tool


class USCoreGetProfileInput(BaseModel):
    uscore_version: str
    profile_name: str


def uscore_get_profile_handler(input: USCoreGetProfileInput) -> dict[str, Any]:
    return get_uscore_profile(input.uscore_version, input.profile_name)


uscore_get_profile_tool = Tool(
    name="uscore.get_profile",
    input_model=USCoreGetProfileInput,
    handler=uscore_get_profile_handler,
)
