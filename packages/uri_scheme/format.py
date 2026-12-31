def format_fhir_uri(version: str, name: str) -> str:
    return f"fhir://{version}/StructureDefinition/{name}"


def format_ig_uri(ig_name: str, ig_version: str, name: str) -> str:
    return f"ig://{ig_name}/{ig_version}/StructureDefinition/{name}"


def format_uscore_uri(version: str, name: str) -> str:
    return f"uscore://{version}/StructureDefinition/{name}"
