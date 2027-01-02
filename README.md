<h1 align="center">fhir-mcp</h1>

<p align="center">
  <strong>Read-only FHIR tools for MCP clients</strong><br />
  Search local implementation guides and look up US Core profiles by version.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-007ec6.svg" alt="MIT license" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.13%2B-3776ab.svg" alt="Python 3.13 or later" /></a>
  <a href="docs/hosting.md#configuration"><img src="https://img.shields.io/badge/storage-SQLite_%7C_PostgreSQL-316192.svg" alt="SQLite or PostgreSQL" /></a>
</p>

<p align="center">
  <a href="docs/tools_and_resources.md">Documentation</a> ·
  <a href="SUPPORT.md">Support</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <a href="#quick-start">Quick&nbsp;start</a> ·
  <a href="#connect-claude-desktop-or-cursor">Clients</a> ·
  <a href="#tools">Tools</a> ·
  <a href="#streamable-http">Streamable&nbsp;HTTP</a> ·
  <a href="#postgresql">PostgreSQL</a> ·
  <a href="#docker-and-tilt">Docker</a>
</p>

---

**Alpha · 0.1.0.** Explore public definitions and compare metadata across releases. This server does not validate instances, certify conformance, or provide clinical advice. **Keep patient data out of queries, prompts, logs, and issue reports.** MCP clients may forward results to their model provider.

## Quick start

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/). SQLite FTS5 powers full-text search by default. CI checks Python 3.13 and 3.14. PostgreSQL, Docker, and Tilt are optional.

```sh
git clone https://github.com/ahambrahmaasmi/fhir-mcp.git
cd fhir-mcp
uv sync --locked
uv run fhir-mcp-index
uv run python -m scripts.smoke_mcp
```

Expect three indexed definitions and a successful demo Patient lookup. Run `uv run fhir-mcp` to start the stdio server, or let your MCP client launch it. The server waits for protocol messages on stdin.

The quick start uses [three synthetic R4 examples](NOTICE) from `demo.fhir.r4`. For specification lookups, put trusted extracted packages in `data/packages/<package>/` (an inner `package/` is supported) and rebuild with `uv run fhir-mcp-index`. The first external package disables all demo fallback. Setting `FHIR_MCP_PACKAGES_DIR` explicitly also disables the demo. An empty rebuild fails and preserves the old index. Run `ig.list` to check which packages you are using. Tool calls never download specifications.

The indexer reads `FHIR_MCP_PACKAGES_DIR`, `FHIR_MCP_FIXTURES_DIR`, and `FHIR_MCP_INDEX_PATH`. Defaults are relative to the current directory. Use absolute paths when launching from an MCP host or an installed wheel. An installed wheel contains the application and indexing commands; fixtures and docs are available in the repository/source archive.

## Connect Claude Desktop or Cursor

After building an index, replace the paths in this configuration with your absolute paths:

```json
{
  "mcpServers": {
    "fhir-mcp": {
      "command": "/absolute/path/to/fhir-mcp/.venv/bin/fhir-mcp",
      "env": {
        "FHIR_MCP_INDEX_PATH": "/absolute/path/to/fhir-mcp/data/index/fhir_index.sqlite"
      }
    }
  }
}
```

The read-only server uses the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) and speaks the [Model Context Protocol](https://modelcontextprotocol.io/) over stdio by default. Logs go to stderr. Example configuration files are in [examples/](examples/).

## Tools

Use `fhir.search` to find the canonical URL and package version. When several profiles match, read the exact `ig://` resource. For example, `ig://hl7.fhir.us.core/5.0.1/StructureDefinition/us-core-patient` requires that package to be indexed.

| Tool | Behavior |
| --- | --- |
| `fhir.get_definition` | Look up a definition by FHIR release, kind, and name; optionally return complete JSON |
| `fhir.search` | Ranked literal full-text search; 1–100 results, default 10 |
| `ig.list` | List indexed specification/IG packages and package versions |
| `uscore.get_profile` | Look up a profile in an exact `hl7.fhir.us.core` package version |
| `fhir.diff_versions` | Compare metadata between two definitions; element comparison is not implemented |

Resource templates: `fhir://{version}/StructureDefinition/{name}`, `ig://{ig_name}/{ig_version}/StructureDefinition/{name}`, and `uscore://{version}/StructureDefinition/{name}`. Prompts: `summarize_profile`, `explain_constraint`, `migration_notes`.

See [tool details](docs/tools_and_resources.md), [URI conventions](docs/uri_conventions.md), and [supported versions](docs/supported_versions.md).

## Streamable HTTP

```sh
uv run fhir-mcp --http
# MCP endpoint: http://127.0.0.1:8080/mcp
curl http://127.0.0.1:8080/health
```

HTTP defaults to loopback, validates Host and Origin headers, and limits bodies to 1 MiB. `/health` is a liveness check; it does not assert that an index exists. An index is required for definition queries. The old custom `invoke_tool` / `list_tools` JSON API has been replaced by standard MCP `tools/call` / `tools/list`.

HTTP has no built-in user authentication. See [hosting](docs/hosting.md) before exposing it beyond your own machine; configure exact allowed hosts/origins and an authenticated TLS proxy. Prefer stdio for personal desktop use.

## PostgreSQL

```sh
uv sync --locked --extra postgres
export POSTGRES_PASSWORD='replace-with-a-strong-local-password'
docker compose -f docker/docker-compose.db.yml up -d
export FHIR_MCP_STORAGE_BACKEND=postgres
export FHIR_MCP_PG_PASSWORD="$POSTGRES_PASSWORD"
uv run python -m scripts.build_index_postgres
uv run fhir-mcp
```

Database indexing is an explicit operation. SQLite rebuilds use atomic file replacement; PostgreSQL rebuilds use a transaction. PostgreSQL credentials are required and are not logged. The provided Compose setup uses PostgreSQL 18 and a new `fhir_mcp_pg18data` volume. Older PostgreSQL 15 volumes are not upgraded or reused; back up and migrate separately if needed.

## Docker and Tilt

```sh
docker build -f docker/Dockerfile -t fhir-mcp .
# Bundles a demo index and runs as a non-root user.
docker run --rm -i fhir-mcp
# HTTP is accessible only through the host's loopback port.
docker run --rm -p 127.0.0.1:8080:8080 fhir-mcp --http --host 0.0.0.0
```

For all-in-one PostgreSQL: set `POSTGRES_PASSWORD`, then run `docker compose -f docker/docker-compose.postgres.yml up --build`. That development setup rebuilds the index on container startup. Use one index writer; do not run concurrent rebuilds. Production readers should use a separate database role with SELECT-only grants.

`tilt up` defaults to SQLite. Set `FHIR_MCP_STORAGE_BACKEND=postgres` and the database credentials above for PostgreSQL development.

## Development and release checks

```sh
uv sync --locked --all-extras
uv run ruff check .
uv run ruff format --check .
uv run mypy apps packages scripts
uv run pytest
uv run bandit -c pyproject.toml -r apps packages scripts -q
uv run pip-audit --local --skip-editable --progress-spinner off
uv build
uv run twine check --strict dist/*
```

The PostgreSQL integration test requires a disposable database and `FHIR_MCP_TEST_POSTGRES=1`; otherwise it is skipped. CI covers both Python versions, PostgreSQL, wheel metadata/installation, audit checks, and both Docker builds. Dependabot checks dependencies, actions, and containers weekly. Build and test the artifacts before any package-registry release; the repository does not automatically publish to PyPI.

See [contributing](CONTRIBUTING.md), [security policy](SECURITY.md), and [release checks](docs/release.md). Code is MIT licensed. Third-party FHIR packages retain their own licenses; downloaded packages, generated indexes, caches, and local secrets are excluded from Git.

See [support](SUPPORT.md), [changes](CHANGELOG.md), and [community guidelines](CODE_OF_CONDUCT.md).

## Project layout

- `apps/mcp_server/`: SDK integration, CLI, handlers, configuration, registries
- `packages/`: shared storage, package loading, full-text search, URIs, utilities
- `scripts/`: indexers, fixture setup, smoke checks
- `tests/`: isolated unit, protocol, and opt-in database tests
- `data/fixtures/`: small synthetic specification examples
- `docs/`, `examples/`: reference material and client configs
- `docker/`, `Tiltfile`, `.github/`: containers, local orchestration, CI
