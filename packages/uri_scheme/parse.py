import re

STANDARD_URI = re.compile(r"^(fhir|uscore)://([^/]+)/StructureDefinition/([^/]+)$")
IG_URI = re.compile(r"^ig://([^/]+)/([^/]+)/StructureDefinition/([^/]+)$")
LEGACY_IG_URI = re.compile(r"^ig://([^/]+)/StructureDefinition/([^/]+)$")


def parse_uri(uri: str) -> dict[str, str] | None:
    if match := IG_URI.fullmatch(uri):
        ig_name, version, name = match.groups()
        return {"scheme": "ig", "ig_name": ig_name, "version": version, "name": name}
    if match := STANDARD_URI.fullmatch(uri):
        scheme, version, name = match.groups()
        return {"scheme": scheme, "version": version, "name": name}
    if match := LEGACY_IG_URI.fullmatch(uri):
        version, name = match.groups()
        return {"scheme": "ig", "version": version, "name": name}
    return None
