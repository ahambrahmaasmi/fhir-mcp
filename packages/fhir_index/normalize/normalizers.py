def normalize_fhir_version(version: str) -> str:
    """Accept release labels and numeric versions from FHIR package metadata."""
    value = str(version).strip()
    aliases = {"R4": "R4", "R4B": "R4B", "R5": "R5"}
    if value.upper() in aliases:
        return aliases[value.upper()]
    for prefix, label in (("4.0.", "R4"), ("4.3.", "R4B"), ("5.0.", "R5")):
        if value.startswith(prefix):
            return label
    return value
