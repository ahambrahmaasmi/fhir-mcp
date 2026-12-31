from typing import Any

from packages.fhir_index.storage.store import get_definition_by_name


def diff_structure_definitions(resource_type: str, v1: str, v2: str) -> dict[str, Any]:
    meta1, json1 = get_definition_by_name(v1, "StructureDefinition", resource_type)
    meta2, json2 = get_definition_by_name(v2, "StructureDefinition", resource_type)
    if not json1 or not json2:
        return {"error": "One or both StructureDefinitions not found"}
    # Minimal diff: just compare meta fields and element paths if available
    diff = {}
    for k in meta1:
        if meta1[k] != meta2.get(k):
            diff[k] = {"v1": meta1[k], "v2": meta2.get(k)}
    # For demo, not a full semantic diff
    return {"meta_diff": diff, "note": "Element path diff not implemented"}
