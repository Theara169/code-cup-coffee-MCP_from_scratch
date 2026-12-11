"""Minimal Stage 1 MCP Server for Code Cup Coffee.

Demonstrates the core MCP Server lifecycle, capability negotiation,
tool discovery, and STDIO transport using the official MCP Python SDK (v2.3.0).
"""

from mcp.server import MCPServer

# Create the MCP server instance.
# `name` is advertised to the MCP Client during the `initialize` handshake.
mcp = MCPServer(
    name="code-cup-coffee-mcp",
    version="0.1.0",
    instructions="Code Cup Coffee MCP Server (Stage 1: Fundamentals).",
)


@mcp.tool()
def ping() -> str:
    """Health-check tool to verify MCP tool discovery and execution."""
    return "pong — Code Cup Coffee MCP Server is running!"


def main() -> None:
    """Entry point for running the MCP Server over STDIO."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
