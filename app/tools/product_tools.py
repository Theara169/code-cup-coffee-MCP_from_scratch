"""Product-related MCP tools for Code Cup Coffee.

Protocol adapter layer: validates MCP inputs, delegates business logic
to `product_service`, and translates domain errors into MCP `ToolError`.
"""

from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from app.services import product_service
from app.services.product_service import CoffeeProduct, MenuResult, SearchResult


def register_product_tools(mcp: MCPServer) -> None:
    """Register all product catalog tools on the given MCPServer instance."""

    @mcp.tool(
        description=(
            "Retrieve the Code Cup Coffee menu. Optionally filter by category "
            "(espresso, brew, cold, pastry) or exclude out-of-stock items."
        )
    )
    async def get_coffee_menu(
        category: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional category filter: 'espresso', 'brew', 'cold', or 'pastry'.",
            ),
        ] = None,
        include_out_of_stock: Annotated[
            bool,
            Field(
                default=True,
                description="Set to false to hide currently out-of-stock items.",
            ),
        ] = True,
    ) -> MenuResult:
        """Return the coffee menu with structured product items."""
        return product_service.list_menu(
            category=category,
            include_out_of_stock=include_out_of_stock,
        )

    @mcp.tool(
        description=(
            "Search Code Cup Coffee products by keyword across product names, "
            "categories, and tasting descriptions."
        )
    )
    async def search_coffee_products(
        query: Annotated[
            str,
            Field(
                min_length=1,
                description="Search keyword, e.g., 'espresso', 'matcha', or 'blueberry'.",
            ),
        ],
    ) -> SearchResult:
        """Search the coffee catalog for matching products."""
        try:
            return product_service.search_products(query)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool(
        description="Get full details (price, stock status, description) for a single product by ID."
    )
    async def get_product_details(
        product_id: Annotated[
            str,
            Field(
                min_length=1,
                description="Unique product ID, e.g., 'esp-01' or 'cld-01'.",
            ),
        ],
    ) -> CoffeeProduct:
        """Retrieve detailed information for a specific coffee product."""
        try:
            return product_service.get_product_by_id(product_id)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
