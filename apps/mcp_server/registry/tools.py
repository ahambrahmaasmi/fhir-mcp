from apps.mcp_server.handlers.diff_versions import diff_versions_tool
from apps.mcp_server.handlers.fhir_get_definition import fhir_get_definition_tool
from apps.mcp_server.handlers.fhir_search import fhir_search_tool
from apps.mcp_server.handlers.ig_list import ig_list_tool
from apps.mcp_server.handlers.uscore_get_profile import uscore_get_profile_tool

TOOL_REGISTRY: dict[str, object] = {
    "fhir.get_definition": fhir_get_definition_tool,
    "fhir.search": fhir_search_tool,
    "ig.list": ig_list_tool,
    "uscore.get_profile": uscore_get_profile_tool,
    "fhir.diff_versions": diff_versions_tool,
}
