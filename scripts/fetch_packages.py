"""Prepare local directories without downloading or generating FHIR definitions."""

from pathlib import Path

from apps.mcp_server.config.settings import Settings
from packages.fhir_index.loaders.package_loader import iter_package_dirs


def main():
    settings = Settings()
    directory = Path(settings.packages_dir)
    directory.mkdir(parents=True, exist_ok=True)
    packages = list(iter_package_dirs(directory))
    if packages:
        print(f"Found {len(packages)} extracted package(s).")
    elif "packages_dir" in settings.model_fields_set or any(directory.iterdir()):
        raise ValueError("Expected extracted FHIR packages containing package.json")
    else:
        print(f"Using demo definitions from {settings.fixtures_dir}")


if __name__ == "__main__":
    main()
