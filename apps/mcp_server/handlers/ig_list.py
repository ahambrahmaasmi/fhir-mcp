from typing import Any

from pydantic import BaseModel

from packages.fhir_index.storage.store import list_igs
from packages.shared.tool import Tool


class IgListInput(BaseModel):
    pass


def ig_list_handler(input: IgListInput) -> list[dict[str, Any]]:
    return list_igs()


ig_list_tool = Tool(
    name="ig.list",
    input_model=IgListInput,
    handler=ig_list_handler,
)
