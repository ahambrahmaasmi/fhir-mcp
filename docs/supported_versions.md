# Supported FHIR versions

The indexer recognizes R4 (4.0.x), R4B (4.3.x), and R5 (5.0.x). Use either the release label or its numeric version for lookups. Release labels are normalized without regard to case. This is indexing support, not conformance certification.

Package metadata may provide `fhirVersion` or a `fhirVersions` array. A resource's own `fhirVersion` takes precedence; otherwise the package's first declared version is used. Packages supporting several releases without per-resource version markers require separate version-specific packages for reliable lookup.

Only three small R4 demo artifacts are bundled in the repository. Supply real FHIR/IG packages under `data/packages/<package>/` (or `<package>/package/`) and run `uv run python -m scripts.build_index`. FHIR release versions and IG package versions are separate: `uscore.get_profile` takes the exact US Core package version, such as `5.0.1`.
