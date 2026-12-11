"""Code Cup Coffee MCP Server entry point (Stage 2: MCP Tools).

Initializes the MCPServer instance, registers domain tool modules,
and runs the server over STDIO transport.
"""

from mcp.server import MCPServer

from app.tools.order_tools import register_order_tools
from app.tools.product_tools import register_product_tools

mcp = MCPServer(
    name="code-cup-coffee-mcp",
    version="0.2.0",
    instructions=(
        "Code Cup Coffee MCP Server. Use the available tools to browse the "
        "coffee menu, search products, inspect product details, calculate order "
        "totals, and check customer order status."
    ),
)


@mcp.tool(description="Health-check tool to verify MCP server connectivity.")
def ping() -> str:
    """Return a simple pong response."""
    return "pong — Code Cup Coffee MCP Server is running!"


# Register Stage 2 business tools
register_product_tools(mcp)
register_order_tools(mcp)


def main() -> None:
    """Entry point for running the MCP Server over STDIO."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
