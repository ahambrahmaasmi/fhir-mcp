"""Bounded, ranked literal full-text search using parameterized SQL."""

import re

from packages.fhir_index.normalize.normalizers import normalize_fhir_version
from packages.fhir_index.storage.sqlite_store import get_connection


def search_definitions(
    query: str,
    version: str | None = None,
    kind: str | None = None,
    ig: str | None = None,
    top_n: int = 10,
):
    if not 1 <= top_n <= 100:
        raise ValueError("top_n must be between 1 and 100")
    if len(query) > 1000:
        raise ValueError("query must be at most 1000 characters")
    tokens = re.findall(r"\w+", query, flags=re.UNICODE)
    if not tokens:
        return []
    # Quote every token so punctuation/FTS operators cannot become query syntax.
    match = " AND ".join('"' + token + '"' for token in tokens)
    sql = "SELECT canonical_url, name, title, type, fhir_version, package_name, package_version, resource_type, summary_text FROM fhir_resources_fts WHERE fhir_resources_fts MATCH ?"
    params: list[str | int] = [match]
    if version:
        sql += " AND fhir_version=?"
        params.append(normalize_fhir_version(version))
    if kind:
        sql += " AND type=?"
        params.append(kind)
    if ig:
        sql += " AND package_name=?"
        params.append(ig)
    sql += " ORDER BY rank, name, canonical_url LIMIT ?"
    params.append(top_n)
    with get_connection() as conn:
        return [dict(row) for row in conn.execute(sql, params)]
