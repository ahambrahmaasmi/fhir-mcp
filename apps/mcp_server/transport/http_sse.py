"""ASGI app factory for the current Streamable HTTP transport.

Run: uvicorn apps.mcp_server.transport.http_sse:create_app --factory
The filename is retained for users of the earlier project layout.
"""

from apps.mcp_server.server import create_http_app


def create_app():
    return create_http_app()
