"""Code Cup Coffee MCP Server entry point (Stage 9: Production Engineering).

Supports both STDIO (local CLI/IDE) and Streamable HTTP (remote/Docker)
transports via `MCP_TRANSPORT`.
"""

import uvicorn

from mcp.server import MCPServer

from app.config import configure_logging, get_http_settings, get_transport
from app.http_server import create_http_app
from app.prompts.business_prompts import register_business_prompts
from app.resources.business_resources import register_business_resources
from app.resources.product_resources import register_product_resources
from app.tools.inventory_tools import register_inventory_tools
from app.tools.order_tools import register_order_tools
from app.tools.product_tools import register_product_tools
from app.tools.sales_tools import register_sales_tools
from scripts.seed_database import ensure_database_initialized

logger = configure_logging()
ensure_database_initialized()

mcp = MCPServer(
    name="code-cup-coffee-mcp",
    version="1.0.0",
    instructions=(
        "Code Cup Coffee MCP Server. Use tools for catalog queries, order "
        "calculations, sales reports, and inventory checks; use resources "
        "(coffee://...) for reusable data; and use prompts for guided workflows."
    ),
)


@mcp.tool(description="Health-check tool to verify MCP server connectivity.")
def ping() -> str:
    """Return a simple pong response."""
    return "pong — Code Cup Coffee MCP Server is running!"


# Register Stage 2 & Stage 5 business tools
register_product_tools(mcp)
register_order_tools(mcp)
register_sales_tools(mcp)
register_inventory_tools(mcp)

# Register Stage 3 business resources
register_product_resources(mcp)
register_business_resources(mcp)

# Register Stage 4 business prompts
register_business_prompts(mcp)


def main() -> None:
    """Entry point supporting STDIO and Streamable HTTP transports."""
    transport = get_transport()
    if transport == "streamable-http":
        host, port, stateless = get_http_settings()
        logger.info(
            "Starting Code Cup Coffee MCP Server over Streamable HTTP (%s:%s, stateless=%s)",
            host,
            port,
            stateless,
        )
        app = create_http_app(mcp, host=host, stateless_http=stateless)
        uvicorn.run(app, host=host, port=port, log_level="info")
    else:
        logger.info("Starting Code Cup Coffee MCP Server over STDIO")
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
