"""Atomic cache writes with hashed filenames to keep keys inside the cache directory."""

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any

from packages.shared.json_text import dump_compact_json, parse_json


def _path(key: str) -> Path:
    directory = Path(os.environ.get("FHIR_MCP_CACHE_DIR", "data/cache"))
    return directory / (hashlib.sha256(key.encode()).hexdigest() + ".json")


def read_cache(key: str) -> dict[str, Any] | None:
    try:
        return parse_json(_path(key).read_bytes().decode("utf-8"))
    except FileNotFoundError:
        return None


def write_cache(key: str, data: dict[str, Any]) -> None:
    path = _path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temp_path = Path(stream.name)
            stream.write(dump_compact_json(data).encode("utf-8"))
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
