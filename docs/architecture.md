# Architecture

The CLI (`apps/mcp_server/main.py`) starts the official MCP Python SDK server from `apps/mcp_server/server.py`. Stdio and Streamable HTTP share the same five tools, three resource templates, and three prompts. Schema validation, protocol negotiation, request IDs, notifications, and transport framing belong to the SDK.

Pydantic input models and pure handlers live in `apps/mcp_server/handlers/`. Shared `Tool` descriptors preserve the programmatic registry. `packages/fhir_index/storage/store.py` selects SQLite or PostgreSQL from the environment when called. Readers never change indexed definitions. SQLite connections are opened read-only and closed per operation. PostgreSQL uses a lazily initialized, thread-safe connection pool with timeouts; a deployment uses one database configuration for its process lifetime.

The default index uses synthetic artifacts only when no external packages are present. Explicit package paths disable demo mode. A shared package loader streams supported artifacts from extracted package directories. It normalizes numeric FHIR release versions and deduplicates package/version/canonical identities. SQLite indexing batches inserts in one transaction, creates composite lookup indexes, rebuilds FTS5, and atomically replaces the target file. A failed rebuild leaves the prior index intact. PostgreSQL indexing uses batched `execute_values` and one replacement transaction.

Search values are parameterized. SQLite quotes literal word tokens and ranks with FTS5 BM25; PostgreSQL uses `plainto_tsquery` and `ts_rank`. The optional IG filter is an exact package name. Both paths cap results at 100. Word stemming and tokenization differ between the engines.

FHIR packages and generated indexes stay local and out of version control. The three checked-in fixtures are small synthetic examples, not a complete FHIR package. The server accepts specification queries only. Metadata comparison excludes source paths.
