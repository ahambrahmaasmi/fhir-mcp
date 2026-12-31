# Tools and Resources

## Tools

Use only public specification packages. Keep patient data out of queries, prompts and logs.
Lookups return package name and version, canonical URL, FHIR release and definition metadata.
The demo package is named `demo.fhir.r4`. Its titles and canonical URLs identify synthetic artifacts.
Rebuild any older index to remove demo fallback and stored absolute source paths.

Name and canonical suffix matching is literal and case-sensitive. A release lookup prefers the
matching core package (for example `hl7.fhir.r4.core`). Multiple matches at the winning priority
produce an ambiguity error. Use `fhir.search` to find the package, then read the exact
`ig://` resource for a StructureDefinition. For other kinds, build a narrower index.

### fhir.get_definition
- **Input:** `version`, `kind`, `name`, `include_json` (optional)
- **Output:** Normalized metadata; optionally, complete parsed JSON payload.
- **Description:** Returns a FHIR definition (StructureDefinition, ValueSet, CodeSystem) by version, kind, and name.

### fhir.search
- **Input:** `query`, `version` (optional), `kind` (optional), `ig` (optional), `top_n` (default 10, bounded to 1–100)
- **Output:** List of matching resources with metadata.
- **Description:** Ranked literal word search over indexed FHIR resources. Queries are limited to 1,000 characters. `ig` is an exact package-name filter.

### ig.list
- **Input:** (none)
- **Output:** List of indexed specification/IG packages (name, version, fhir_version).
- **Description:** Lists all indexed Implementation Guides.

### uscore.get_profile
- **Input:** `uscore_version`, `profile_name`
- **Output:** US Core profile metadata and JSON.
- **Description:** Fetches a US Core profile by exact package version and profile name (or canonical URL suffix).

### fhir.diff_versions
- **Input:** `resource_type`, `v1`, `v2`
- **Output:** Diff of metadata between two versions.
- **Description:** Compares StructureDefinitions across FHIR versions (basic diff).

## Resources (Read-Only URIs)
- `fhir://{version}/StructureDefinition/{name}`
- `ig://{ig_name}/{ig_version}/StructureDefinition/{name}`
- `uscore://{version}/StructureDefinition/{name}`

See [uri_conventions.md](uri_conventions.md) for details.

## Prompts

### summarize_profile
Summarize a FHIR profile in plain language.

### explain_constraint
Explain a constraint in a StructureDefinition.

### migration_notes
Describe migration notes between FHIR versions.
