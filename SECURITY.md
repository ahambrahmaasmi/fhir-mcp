# Security policy

## Report privately

Use [Report a vulnerability](https://github.com/ahambrahmaasmi/fhir-mcp/security/advisories/new).
Include the affected commit, operating system, transport, backend, impact and a minimal
synthetic reproduction. Keep the report private while the maintainer investigates.
Never send patient records, database dumps, credentials or unredacted logs. If the reporting
form is unavailable, use the maintainer’s [profile](https://github.com/chaets) to request
a private channel. Share no details in a public issue or pull request.

The maintainer handles security fixes on the latest `main` snapshot on a best-effort basis.
Older alpha commits receive no backports.

## Trust boundaries

- Index only trusted public specification artifacts. Review each package’s origin,
  version, checksum and license. Tool results and prompts may reach an external model.
  Treat retrieved text as untrusted content. Keep patient data out of requests,
  screenshots, logs, examples, and support channels.
- Prefer stdio. HTTP listens on loopback and checks Host and Origin. Anyone who can
  reach the endpoint with an allowed host can issue queries. For shared hosting use an
  authenticated TLS proxy, restrict network access and apply rate limits.
  See [hosting](docs/hosting.md).
- Use a dedicated database for indexing. A rebuild replaces all indexed definitions.
  Give server readers SELECT-only access. Keep generated indexes, downloaded
  packages and environment files out of version control.
- If a credential is exposed, revoke and rotate it immediately, review provider
  access logs, then report the affected location privately without the value.
