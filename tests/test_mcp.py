import asyncio
import json
import os
import sys

import pytest
from mcp import Client, MCPError, StdioServerParameters
from starlette.testclient import TestClient

from apps.mcp_server.server import create_http_app, create_server


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_stdio_protocol(indexed_db, mode):
    async def check():
        target = StdioServerParameters(
            command=sys.executable, args=["-m", "apps.mcp_server.main"], env=dict(os.environ)
        )
        async with Client(target, mode=mode) as client:
            tools = await client.list_tools()
            assert {tool.name for tool in tools.tools} == {
                "fhir.get_definition",
                "fhir.search",
                "ig.list",
                "uscore.get_profile",
                "fhir.diff_versions",
            }
            result = await client.call_tool("fhir.search", {"query": "patient"})
            assert not result.is_error
            assert "Patient" in str(result.content)
            resource = await client.read_resource("fhir://R4/StructureDefinition/Patient")
            assert json.loads(resource.contents[0].text)["resourceType"] == "StructureDefinition"
            templates = await client.list_resource_templates()
            assert len(templates.resource_templates) == 3
            prompts = await client.list_prompts()
            assert len(prompts.prompts) == 3
            prompt = await client.get_prompt(
                "summarize_profile", {"uri": "fhir://R4/StructureDefinition/Patient"}
            )
            assert prompt.messages

    asyncio.run(check())


def test_tool_validation_and_complete_json(indexed_db):
    async def check():
        async with Client(create_server()) as client:
            bad = await client.call_tool("fhir.search", {"query": "patient", "top_n": -1})
            assert bad.is_error
            result = await client.call_tool(
                "fhir.get_definition",
                {
                    "version": "R4",
                    "kind": "StructureDefinition",
                    "name": "Patient",
                    "include_json": True,
                },
            )
            assert not result.is_error
            assert result.structured_content["json"]["resourceType"] == "StructureDefinition"
            assert "json_path" not in result.structured_content["meta"]
            result = await client.call_tool("validate.instance", {"resource_json": {}})
            assert result.is_error

    asyncio.run(check())


def test_http_host_origin_and_body_limits(indexed_db):
    app = create_http_app()
    with TestClient(app, base_url="http://127.0.0.1:8080") as client:
        assert client.get("/health").json() == {"status": "ok"}
        headers = {"accept": "application/json, text/event-stream"}
        assert (
            client.post("/mcp", headers={**headers, "host": "evil.example"}, json={}).status_code
            == 421
        )
        assert (
            client.post(
                "/mcp", headers={**headers, "origin": "https://evil.example"}, json={}
            ).status_code
            == 403
        )
        assert (
            client.post("/mcp", headers=headers, content=b"x" * (1024 * 1024 + 1)).status_code
            == 413
        )
        assert client.post("/mcp", headers=headers, content=b"{").status_code == 400
        result = client.post(
            "/mcp",
            headers={**headers, "mcp-protocol-version": "2026-07-28", "mcp-method": "tools/list"},
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
                "params": {
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                    }
                },
            },
        )
        assert result.status_code == 200
        assert len(result.json()["result"]["tools"]) == 5


USCORE_PROFILE_URI = "uscore://5.0.1/StructureDefinition/us-core-patient"


def read_uscore_resource() -> str:
    async def read():
        async with Client(create_server()) as client:
            result = await client.read_resource(USCORE_PROFILE_URI)
            return result.contents[0].text

    return asyncio.run(read())


def test_uscore_resource_text_is_compact_with_non_ascii_unescaped(set_payload):
    """Pins existing behaviour: the text matches what the previous server returned."""
    # Stored the way the index loader stores a package file: non-ASCII text is escaped.
    set_payload(
        "USCorePatientProfile",
        json.dumps(
            {
                "resourceType": "StructureDefinition",
                "name": "Café 😀 \u2013 中文",
                "description": 'quote " backslash \\ slash / tab \t control \x01',
                "experimental": False,
                "publisher": None,
                "count": 3,
                "ratio": 1.5,
                "nested": {"items": [1, "two", [], {}], "empty": {}},
            }
        ),
    )
    assert read_uscore_resource() == (
        '{"resourceType":"StructureDefinition","name":"Café 😀 – 中文",'
        '"description":"quote \\" backslash \\\\ slash / tab \\t control \\u0001",'
        '"experimental":false,"publisher":null,"count":3,"ratio":1.5,'
        '"nested":{"items":[1,"two",[],{}],"empty":{}}}'
    )


@pytest.mark.parametrize("spelling", ["1e-07", "2.5e-06", "1e-05", "9.9e-05"])
def test_uscore_resource_keeps_the_float_spelling_the_index_stores(set_payload, spelling):
    # The index stores floats as Python spells them. The previous library respelled those
    # below 1e-4 (1e-7, 0.00001, 0.000099); the stored spelling is now kept.
    set_payload(
        "USCorePatientProfile", f'{{"resourceType": "StructureDefinition", "v": {spelling}}}'
    )
    assert read_uscore_resource() == f'{{"resourceType":"StructureDefinition","v":{spelling}}}'


def test_uscore_resource_refuses_non_finite_numbers_and_lone_surrogates(
    set_payload, refused_payload
):
    """Pins existing behaviour: the previous server refused each of these."""
    set_payload("USCorePatientProfile", refused_payload)

    async def check():
        async with Client(create_server()) as client:
            with pytest.raises(MCPError):
                await client.read_resource(USCORE_PROFILE_URI)

    asyncio.run(check())


def test_uscore_resource_keeps_integers_beyond_64_bits_exactly(set_payload):
    set_payload(
        "USCorePatientProfile", '{"resourceType": "StructureDefinition", "v": 18446744073709551616}'
    )
    assert read_uscore_resource() == (
        '{"resourceType":"StructureDefinition","v":18446744073709551616}'
    )


def call_json_tools():
    """Call both tools that return the stored JSON: fhir.get_definition and uscore.get_profile."""

    async def call():
        async with Client(create_server()) as client:
            definition = await client.call_tool(
                "fhir.get_definition",
                {
                    "version": "R4",
                    "kind": "StructureDefinition",
                    "name": "Patient",
                    "include_json": True,
                },
            )
            profile = await client.call_tool(
                "uscore.get_profile", {"uscore_version": "5.0.1", "profile_name": "us-core-patient"}
            )
            return definition, profile

    return asyncio.run(call())


def test_json_tools_keep_integers_beyond_64_bits_exactly(set_payload):
    payload = '{"resourceType": "StructureDefinition", "v": 18446744073709551616}'
    set_payload("Patient", payload)
    set_payload("USCorePatientProfile", payload)
    definition, profile = call_json_tools()
    assert not definition.is_error
    assert not profile.is_error
    for value in (
        definition.structured_content["json"]["v"],
        profile.structured_content["json"]["v"],
    ):
        assert type(value) is int
        assert value == 2**64


def test_json_tools_report_an_error_for_a_refused_payload(set_payload, refused_payload):
    """Pins existing behaviour: the previous server answered each of these with a tool error."""
    set_payload("Patient", refused_payload)
    set_payload("USCorePatientProfile", refused_payload)
    definition, profile = call_json_tools()
    assert definition.is_error
    assert profile.is_error
