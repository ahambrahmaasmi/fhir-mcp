# Sample prompts and tool calls

- Summarize the US Core Patient profile in plain language and cite its version.
- Explain the Must Support requirement on Patient.identifier in US Core.
- Compare Patient metadata between R4 and R5, then read the definitions to verify element changes.

Use an MCP client to construct protocol messages. The SDK handles discovery, protocol-version envelopes, IDs, and transport headers:

```python
import asyncio
from mcp import Client, StdioServerParameters


async def main():
    target = StdioServerParameters(
        command="/absolute/path/to/fhir-mcp/.venv/bin/fhir-mcp",
        env={"FHIR_MCP_INDEX_PATH": "/absolute/path/to/fhir-mcp/data/index/fhir_index.sqlite"},
    )
    async with Client(target) as client:
        print(await client.list_tools())
        print(
            await client.call_tool("fhir.search", {"query": "Patient", "version": "R4", "top_n": 5})
        )
        print(
            await client.call_tool(
                "fhir.get_definition",
                {
                    "version": "R4",
                    "kind": "StructureDefinition",
                    "name": "Patient",
                    "include_json": True,
                },
            )
        )
        print(await client.call_tool("ig.list", {}))
        # Requires an indexed US Core 5.0.1 package.
        print(
            await client.call_tool(
                "uscore.get_profile",
                {
                    "uscore_version": "5.0.1",
                    "profile_name": "us-core-patient",
                },
            )
        )
        # Requires both FHIR releases; reports metadata differences only.
        print(
            await client.call_tool(
                "fhir.diff_versions",
                {
                    "resource_type": "Patient",
                    "v1": "R4",
                    "v2": "R5",
                },
            )
        )
        print(await client.read_resource("fhir://R4/StructureDefinition/Patient"))


asyncio.run(main())
```

For a running HTTP server, replace `Client(target)` with `Client("http://127.0.0.1:8080/mcp")`.
