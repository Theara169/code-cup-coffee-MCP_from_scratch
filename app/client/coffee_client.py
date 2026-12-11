"""Standalone Stage 6 MCP Client for Code Cup Coffee.

Demonstrates the full MCP Client lifecycle over STDIO transport:
1. Spawning & connecting to the MCP Server
2. Initialization handshake & capability negotiation
3. Discovering tools, resources, resource templates, and prompts
4. Calling tools, reading resources, and retrieving prompts
5. Handling tool/resource errors and unexpected server disconnections

Run standalone:
    python -m app.client.coffee_client
"""

from contextlib import AsyncExitStack
import sys
from typing import Any

import anyio
from mcp import ClientSession, MCPError, StdioServerParameters
from mcp.client.stdio import stdio_client


class CoffeeMCPClient:
    """Async context-managed MCP Client for Code Cup Coffee."""

    def __init__(
        self,
        command: str | None = None,
        args: list[str] | None = None,
    ) -> None:
        self._server_params = StdioServerParameters(
            command=command or sys.executable,
            args=args if args is not None else ["-m", "app.server"],
        )
        self._exit_stack: AsyncExitStack | None = None
        self.session: ClientSession | None = None
        self.init_result: Any = None

    async def __aenter__(self) -> "CoffeeMCPClient":
        """Connect to the MCP server and perform the initialization handshake."""
        self._exit_stack = AsyncExitStack()
        try:
            read_stream, write_stream = await self._exit_stack.enter_async_context(
                stdio_client(self._server_params)
            )
            self.session = await self._exit_stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )
            self.init_result = await self.session.initialize()
            return self
        except Exception:
            await self._exit_stack.aclose()
            self._exit_stack = None
            self.session = None
            raise

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Close the client session and terminate the STDIO server cleanly."""
        if self._exit_stack is not None:
            await self._exit_stack.aclose()
            self._exit_stack = None
            self.session = None

    def _require_session(self) -> ClientSession:
        """Ensure the client is connected before issuing protocol requests."""
        if self.session is None:
            raise ConnectionError("MCP Client is not connected. Use 'async with'.")
        return self.session

    async def list_tools(self) -> list[Any]:
        """Discover available tools from the server."""
        session = self._require_session()
        result = await session.list_tools()
        return result.tools

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        """Execute a tool on the server and return the CallToolResult."""
        session = self._require_session()
        return await session.call_tool(name, arguments or {})

    async def list_resources(self) -> tuple[list[Any], list[Any]]:
        """Discover static resources and resource templates."""
        session = self._require_session()
        static_res = await session.list_resources()
        templates_res = await session.list_resource_templates()
        return static_res.resources, templates_res.resource_templates

    async def read_resource(self, uri: str) -> str:
        """Read a resource by URI and return its text content."""
        session = self._require_session()
        result = await session.read_resource(uri)
        return result.contents[0].text

    async def list_prompts(self) -> list[Any]:
        """Discover available prompt templates."""
        session = self._require_session()
        result = await session.list_prompts()
        return result.prompts

    async def get_prompt(
        self, name: str, arguments: dict[str, str] | None = None
    ) -> list[Any]:
        """Retrieve rendered prompt messages."""
        session = self._require_session()
        result = await session.get_prompt(name, arguments or {})
        return result.messages


async def run_demo() -> None:
    """Interactive-style demonstration of all MCP Client capabilities."""
    try:
        async with CoffeeMCPClient() as client:
            info = client.init_result.server_info
            caps = client.init_result.capabilities
            print(f"Connected to: {info.name} v{info.version}")
            print(f"Protocol version: {client.init_result.protocol_version}")
            print(
                f"Negotiated capabilities -> tools={caps.tools is not None}, "
                f"resources={caps.resources is not None}, "
                f"prompts={caps.prompts is not None}"
            )

            tools = await client.list_tools()
            print(f"\nDiscovered {len(tools)} tools: {[t.name for t in tools]}")

            static_res, templates = await client.list_resources()
            print(f"Discovered {len(static_res)} static resources: {[str(r.uri) for r in static_res]}")
            print(f"Discovered {len(templates)} templates: {[t.uri_template for t in templates]}")

            prompts = await client.list_prompts()
            print(f"Discovered {len(prompts)} prompts: {[p.name for p in prompts]}")

            print("\nCalling tool: calculate_order_total...")
            calc = await client.call_tool(
                "calculate_order_total",
                {"items": [{"product_id": "esp-01", "quantity": 2}], "tax_rate": 0.08},
            )
            print("Result:", calc.structured_content)

            print("\nReading resource: coffee://business/info...")
            biz_info = await client.read_resource("coffee://business/info")
            print(biz_info)

            print("\nRetrieving prompt: customer_support...")
            msgs = await client.get_prompt(
                "customer_support",
                {"customer_issue": "Checking pickup time", "order_id": "ORD-1002"},
            )
            print("Prompt message:", msgs[0].content.text)

    except (MCPError, ConnectionError, OSError) as exc:
        print(f"MCP Client error / disconnection: {exc}", file=sys.stderr)
    except ExceptionGroup as eg:
        print(f"MCP transport disconnected: {eg.exceptions}", file=sys.stderr)


if __name__ == "__main__":
    anyio.run(run_demo)
