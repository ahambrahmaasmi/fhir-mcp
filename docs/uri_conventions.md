# URI Conventions

The MCP server exposes read-only resources via custom URI schemes:

## Schemes

### fhir://
- Pattern: `fhir://{version}/StructureDefinition/{name}`
- Example: `fhir://R4/StructureDefinition/Patient`
- Resolves by release, preferring its core package. An ambiguous lookup fails. On a demo index the result is synthetic.

### ig://
- Pattern: `ig://{ig_name}/{ig_version}/StructureDefinition/{name}`
- Example: `ig://hl7.fhir.us.core/5.0.1/StructureDefinition/us-core-patient`
- Resolves a StructureDefinition by exact package name, package version, and profile name or URL suffix.

### uscore://
- Pattern: `uscore://{version}/StructureDefinition/{name}`
- Example: `uscore://5.0.1/StructureDefinition/us-core-patient`
- Convenience scheme for US Core profiles.

## Parsing
Use `packages/uri_scheme/parse.py` for parsing URIs into components.

## Formatting
Use `packages/uri_scheme/format.py` for building URIs from components.
