# Hosting

## Stdio

Run `.venv/bin/fhir-mcp` or `uv run fhir-mcp`. Configure `FHIR_MCP_INDEX_PATH` with an absolute path in clients. Stdio requires no listening port. Logs go to stderr.

## Streamable HTTP

`uv run fhir-mcp --http` serves standard MCP at `http://127.0.0.1:8080/mcp` and liveness at `/health`. It replaces the prototype's custom REST/JSON API. Use an MCP client SDK or Inspector to call tools.

For a remote deployment, put an authenticated TLS reverse proxy in front of the server, restrict direct access to its port, configure proxy request timeouts/rate limits, and set exact Host/Origin allowlists. The server itself does not authenticate users.

```sh
export FHIR_MCP_ALLOWED_HOSTS='["mcp.example.com", "mcp.example.com:443"]'
export FHIR_MCP_ALLOWED_ORIGINS='["https://app.example.com"]'
uv run fhir-mcp --http --host 0.0.0.0
```

Keep DNS rebinding protection enabled. The SDK enforces a 1 MiB body limit configured by this application. Uvicorn limits concurrent connections to 100. `/health` is liveness only and contains no database diagnostics.

The ASGI factory is `apps.mcp_server.transport.http_sse:create_app`; its historical filename now provides Streamable HTTP rather than the deprecated SSE transport. For a custom ASGI deployment, use `uvicorn apps.mcp_server.transport.http_sse:create_app --factory` and set your own server timeouts/connection limits.

## Docker

Run `docker build -f docker/Dockerfile -t fhir-mcp .` from the repository root. The SQLite image includes a demo index. To use other packages, rebuild the index and mount the index directory read-only. Real downloaded packages are excluded from build context; build a local index and mount `data/index` read-only when using real definitions. The PostgreSQL Compose application mounts package and fixture directories read-only and rebuilds its database on startup; use it for development with a single writer.

PostgreSQL 18 uses a dedicated new volume mounted at `/var/lib/postgresql`. Do not attach old PostgreSQL 15 data directories to it. Migrate existing databases with a backup/restore or a supported PostgreSQL upgrade process.

## Configuration

| Environment variable | Default / purpose |
| --- | --- |
| `FHIR_MCP_INDEX_PATH` | `data/index/fhir_index.sqlite` |
| `FHIR_MCP_PACKAGES_DIR` | `data/packages` |
| `FHIR_MCP_FIXTURES_DIR` | `data/fixtures` |
| `FHIR_MCP_CACHE_DIR` | `data/cache` for optional cache helpers |
| `FHIR_MCP_LOG_LEVEL` | `INFO` |
| `FHIR_MCP_STORAGE_BACKEND` | `sqlite`; also `postgres` or `postgresql` |
| `FHIR_MCP_PG_HOST`, `FHIR_MCP_PG_PORT` | `localhost`, `5432` |
| `FHIR_MCP_PG_DATABASE`, `FHIR_MCP_PG_USER` | `fhir_mcp`, `fhir_mcp` |
| `FHIR_MCP_PG_PASSWORD` | Required for PostgreSQL; no default credential |
| `FHIR_MCP_ALLOWED_HOSTS` | JSON array; loopback hosts with ports |
| `FHIR_MCP_ALLOWED_ORIGINS` | JSON array; HTTP loopback origins |

`FHIR_MCP_DATA_DIR` is retained as descriptive configuration; set the specific path variables to change index/package/fixture locations. Environment files are not loaded automatically. Export variables in the shell or pass them through your process manager; Docker Compose can read its standard `.env` file.
