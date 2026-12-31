"""Exercise a demo installation through the MCP client, including outside the checkout."""

import argparse
import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters
from mcp.types import TextResourceContents


async def check(url: str | None):
    target = url or StdioServerParameters(
        command=sys.executable,
        args=["-m", "apps.mcp_server.main"],
        env={
            "FHIR_MCP_INDEX_PATH": os.environ.get(
                "FHIR_MCP_INDEX_PATH", "data/index/fhir_index.sqlite"
            )
        },
    )
    async with Client(target) as client:
        tools = await client.list_tools()
        names = {tool.name for tool in tools.tools}
        if names != {
            "fhir.get_definition",
            "fhir.search",
            "ig.list",
            "uscore.get_profile",
            "fhir.diff_versions",
        }:
            raise RuntimeError("Unexpected MCP tool inventory")
        if len((await client.list_resource_templates()).resource_templates) != 3:
            raise RuntimeError("Expected three resource templates")
        if len((await client.list_prompts()).prompts) != 3:
            raise RuntimeError("Expected three prompts")
        result = await client.call_tool(
            "fhir.get_definition",
            {"version": "R4", "kind": "StructureDefinition", "name": "Patient"},
        )
        content = result.structured_content or {}
        meta = content.get("meta", {})
        if result.is_error or meta.get("package_name") != "demo.fhir.r4" or "json_path" in meta:
            raise RuntimeError("Expected path-free demo Patient metadata")
        resource = await client.read_resource("fhir://R4/StructureDefinition/Patient")
        content_item = resource.contents[0]
        if not isinstance(content_item, TextResourceContents):
            raise RuntimeError("Expected JSON text")
        patient = json.loads(content_item.text)
        if patient.get("url") != "https://example.org/fhir/StructureDefinition/Patient":
            raise RuntimeError("Expected the synthetic Patient definition")
        print(f"{url or 'stdio'}: five tools, three templates, three prompts, demo Patient OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Streamable HTTP endpoint (default stdio)")
    args = parser.parse_args()
    asyncio.run(asyncio.wait_for(check(args.url), timeout=30))


if __name__ == "__main__":
    main()
