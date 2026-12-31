"""Shared FHIR package discovery and streaming resource extraction."""

import json
import logging
from pathlib import Path

from apps.mcp_server.config.settings import Settings
from packages.fhir_index.normalize.normalizers import normalize_fhir_version

logger = logging.getLogger(__name__)


def load_package(package_dir: str | Path):
    path = Path(package_dir) / "package.json"
    return json.loads(path.read_text()) if path.exists() else None


def iter_package_dirs(directory: str | Path):
    directory = Path(directory)
    if not directory.is_dir():
        return
    for entry in sorted(directory.iterdir()):
        for candidate in (entry, entry / "package"):
            if (candidate / "package.json").is_file():
                yield candidate
                break


def list_packages():
    return [load_package(path) for path in iter_package_dirs(Settings().packages_dir)]


def iter_resources(settings: Settings):
    seen = set()
    packages = Path(settings.packages_dir)
    # A missing explicit mount or an unreadable package must not replace a real index
    # with demo data. Only an empty default packages directory enables demo mode.
    use_demo = "packages_dir" not in settings.model_fields_set and (
        not packages.exists() or (packages.is_dir() and not any(packages.iterdir()))
    )
    directory = settings.fixtures_dir if use_demo else settings.packages_dir
    for package_dir in iter_package_dirs(directory):
        metadata = load_package(package_dir)
        if not metadata:
            continue
        version = metadata.get("fhirVersion") or metadata.get("fhirVersions") or "unknown"
        if isinstance(version, list):
            version = version[0] if version else "unknown"
        for file in sorted(package_dir.glob("*.json")):
            if file.name == "package.json":
                continue
            try:
                resource = json.loads(file.read_text())
            except (OSError, ValueError) as exc:
                logger.warning("Skipping unreadable artifact %s: %s", file.name, type(exc).__name__)
                continue
            if not isinstance(resource, dict) or resource.get("resourceType") not in {
                "StructureDefinition",
                "ValueSet",
                "CodeSystem",
            }:
                continue
            record = {
                "canonical_url": resource.get("url", ""),
                "name": resource.get("name", resource.get("id", "")),
                "title": resource.get("title", ""),
                "type": resource["resourceType"],
                "fhir_version": normalize_fhir_version(resource.get("fhirVersion") or version),
                "package_name": metadata.get("name", package_dir.name),
                "package_version": metadata.get("version", "unknown"),
                "resource_type": resource.get("type", ""),
                "json_path": file.name,
                "summary_text": resource.get("description", ""),
                "json_payload": json.dumps(resource),
            }
            key = (
                record["package_name"],
                record["package_version"],
                record["canonical_url"] or file.name,
            )
            if key in seen:
                continue
            seen.add(key)
            yield record
