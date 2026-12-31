"""FHIR MCP command-line entry point."""

import argparse
import logging
import sys

from apps.mcp_server.config.settings import Settings
from apps.mcp_server.server import create_http_app, create_server


def run_stdio():
    create_server().run(transport="stdio")


def run_http(host: str = "127.0.0.1", port: int = 8080):
    import uvicorn

    uvicorn.run(
        create_http_app(),
        host=host,
        port=port,
        timeout_keep_alive=5,
        limit_concurrency=100,
        timeout_graceful_shutdown=10,
    )


def main():
    parser = argparse.ArgumentParser(description="Read-only FHIR specification MCP server")
    parser.add_argument("--http", action="store_true", help="Serve Streamable HTTP at /mcp")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    args = parser.parse_args()
    logging.basicConfig(stream=sys.stderr, level=Settings().log_level)
    if args.http:
        run_http(args.host, args.port)
    else:
        run_stdio()


if __name__ == "__main__":
    main()
