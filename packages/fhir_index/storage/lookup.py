"""Shared literal lookup and result selection for SQLite and PostgreSQL."""

from packages.fhir_index.normalize.normalizers import normalize_fhir_version

# Use an explicit public projection, including when reading a pre-alpha index.
_FIELDS = """
    SELECT canonical_url, name, title, type, fhir_version, package_name, package_version,
           resource_type, summary_text, json_payload
    FROM fhir_resources
"""
# A URL suffix is a literal identifier. SQL LIKE would interpret % and _ in names.
_MATCH = " AND (name = ? OR substr(canonical_url, length(canonical_url) - length(?) + 1) = ?)"
_BY_RELEASE = (
    _FIELDS
    + " WHERE fhir_version = ? AND type = ?"
    + _MATCH
    + " ORDER BY CASE WHEN package_name = ? THEN 0 ELSE 1 END LIMIT 2"
)
_BY_PACKAGE = (
    _FIELDS
    + " WHERE package_name = ? AND package_version = ? AND type = 'StructureDefinition'"
    + _MATCH
    + " LIMIT 2"
)


def by_release(version: str, kind: str, name: str):
    release = normalize_fhir_version(version)
    core = f"hl7.fhir.{release.lower()}.core"
    suffix = "/" + name
    return _BY_RELEASE, (release, kind, name, suffix, suffix, core), core


def by_package(package_name: str, package_version: str, name: str):
    suffix = "/" + name
    return _BY_PACKAGE, (package_name, package_version, name, suffix, suffix), None


def select_definition(rows, core: str | None):
    if not rows:
        return {}, None
    meta = dict(rows[0])
    if len(rows) > 1:
        if core is None or meta["package_name"] != core or rows[1]["package_name"] == core:
            raise ValueError(
                "Ambiguous definition. Use fhir.search to identify the package and version, "
                "then ig:// for an exact StructureDefinition or a narrower index."
            )
    payload = meta.pop("json_payload")
    return meta, payload
