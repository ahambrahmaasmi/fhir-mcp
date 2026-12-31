# Tiltfile for fhir-mcp local dev

# Configuration: Set to "postgres" or "sqlite"
storage_backend = os.getenv("FHIR_MCP_STORAGE_BACKEND", "sqlite")

# 1. Sync dependencies with uv
local_resource(
    "uv-sync",
    cmd="uv sync --locked --extra postgres",
    deps=["pyproject.toml", "uv.lock"],
    labels=["setup"],
)

if storage_backend == "postgres":
    # Start PostgreSQL via docker-compose
    docker_compose("docker/docker-compose.db.yml")

    # 2. Fetch packages (idempotent)
    local_resource(
        "fetch-packages",
        cmd=".venv/bin/python -m scripts.fetch_packages",
        deps=["scripts/fetch_packages.py"],
        resource_deps=["uv-sync"],
        labels=["setup"],
    )

    # 3. Build PostgreSQL index (idempotent)
    local_resource(
        "build-index",
        cmd="FHIR_MCP_STORAGE_BACKEND=postgres .venv/bin/python -m scripts.build_index_postgres",
        deps=["scripts/build_index_postgres.py", "data/fixtures", "data/packages"],
        resource_deps=["fetch-packages", "postgres"],
        labels=["setup"],
    )

    # 4. Start MCP server (HTTP mode with PostgreSQL)
    local_resource(
        "mcp-server",
        serve_cmd="FHIR_MCP_STORAGE_BACKEND=postgres .venv/bin/python -m apps.mcp_server.main --http --port 8080",
        deps=[
            "apps/mcp_server",
            "packages",
        ],
        resource_deps=["build-index"],
        labels=["server"],
        readiness_probe=probe(http_get=http_get_action(port=8080, path="/health")),
    )
else:
    # SQLite mode (original behavior)

    # 2. Fetch packages (idempotent)
    local_resource(
        "fetch-packages",
        cmd=".venv/bin/python -m scripts.fetch_packages",
        deps=["scripts/fetch_packages.py"],
        resource_deps=["uv-sync"],
        labels=["setup"],
    )

    # 3. Build SQLite index (idempotent)
    local_resource(
        "build-index",
        cmd=".venv/bin/python -m scripts.build_index",
        deps=["scripts/build_index.py", "data/fixtures", "data/packages"],
        resource_deps=["fetch-packages"],
        labels=["setup"],
    )

    # 4. Start MCP server (HTTP mode with SQLite)
    local_resource(
        "mcp-server",
        serve_cmd=".venv/bin/python -m apps.mcp_server.main --http --port 8080",
        deps=[
            "apps/mcp_server",
            "packages",
            "data/index",
        ],
        resource_deps=["build-index"],
        labels=["server"],
        readiness_probe=probe(http_get=http_get_action(port=8080, path="/health")),
    )
