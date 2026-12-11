"""Product-related MCP resources for Code Cup Coffee.

Exposes read-only catalog data via static URIs and URI templates.
"""

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError

from app.services import product_service


def register_product_resources(mcp: MCPServer) -> None:
    """Register coffee menu and product detail resources on the MCPServer."""

    @mcp.resource(
        "coffee://menu",
        name="coffee_menu",
        title="Code Cup Coffee Full Menu",
        description="Complete Code Cup Coffee product catalog in JSON format.",
        mime_type="application/json",
    )
    async def get_menu_resource() -> str:
        """Read-only JSON representation of the full coffee menu."""
        menu = product_service.list_menu()
        return menu.model_dump_json(indent=2)

    @mcp.resource(
        "coffee://products/{product_id}",
        name="coffee_product_detail",
        title="Coffee Product Details",
        description="Detailed JSON information for a specific product by ID (e.g., esp-01).",
        mime_type="application/json",
    )
    async def get_product_resource(product_id: str) -> str:
        """Read-only JSON representation of a single coffee product."""
        try:
            product = product_service.get_product_by_id(product_id)
            return product.model_dump_json(indent=2)
        except ValueError as exc:
            raise ResourceNotFoundError(str(exc)) from exc
