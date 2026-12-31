# Verifying the source alpha

The first public version is an untagged source snapshot. Identify it with
`git rev-parse HEAD` and follow the [CI runs](https://github.com/ahambrahmaasmi/fhir-mcp/actions/workflows/ci.yml)
for that exact revision. The repository distributes source only.

## From a fresh checkout

Run the [quick start](../README.md#quick-start). Expect three demo definitions and
a successful stdio Patient lookup. For HTTP, start `uv run fhir-mcp --http` and run
`uv run python -m scripts.smoke_mcp --url http://127.0.0.1:8080/mcp` in another terminal.
Both checks verify the five tools, three prompts, three templates, and the demo canonical URL.

## Before a snapshot

1. Run the [development checks](../README.md#development-and-release-checks) on Python
   3.13 and 3.14. Check the source archive and wheel contents. Install the wheel into
   a fresh environment, change to an empty directory, point `FHIR_MCP_FIXTURES_DIR` at
   the checkout’s absolute `data/fixtures` path and run `fhir-mcp-index` and
   `python -m scripts.smoke_mcp` with the installed interpreter.
2. Use a disposable PostgreSQL 18 database. Set the connection variables described in
   [hosting](hosting.md) and run
   `FHIR_MCP_TEST_POSTGRES=1 uv run --locked pytest tests/test_postgres.py tests/test_lookup.py`.
   These tests replace the index contents. They cover failed rebuilds and query parity.
3. The container job reads Patient through MCP in the SQLite image and the PostgreSQL
   Compose stack. Use an isolated checkout and a fresh database volume.
4. Inspect Git history, source, build context and generated archives for credentials,
   private infrastructure references and sensitive data. Check fixture provenance,
   client examples, reporting links and the exact workflow results before publishing.
