"""Order-related MCP tools for Code Cup Coffee.

Protocol adapter layer: delegates order calculations and status lookups
to `order_service` and surfaces domain errors as MCP `ToolError`.
"""

from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from app.services import order_service
from app.services.order_service import (
    OrderItemRequest,
    OrderStatusResult,
    OrderTotalResult,
)


def register_order_tools(mcp: MCPServer) -> None:
    """Register all order tools on the given MCPServer instance."""

    @mcp.tool(
        description=(
            "Calculate the itemized subtotal, tax, and final total for a coffee order. "
            "Validates product IDs, quantities, and stock availability."
        )
    )
    async def calculate_order_total(
        items: Annotated[
            list[OrderItemRequest],
            Field(
                min_length=1,
                description="List of items to order, each with product_id and quantity.",
            ),
        ],
        tax_rate: Annotated[
            float,
            Field(
                default=0.08,
                ge=0.0,
                le=0.5,
                description="Sales tax rate as a decimal (e.g., 0.08 for 8%).",
            ),
        ] = 0.08,
    ) -> OrderTotalResult:
        """Calculate the total cost of a coffee order."""
        try:
            return order_service.calculate_order_total(items=items, tax_rate=tax_rate)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool(
        description="Check the current fulfillment status and summary of a customer order by order ID."
    )
    async def check_order_status(
        order_id: Annotated[
            str,
            Field(
                min_length=1,
                description="Customer order ID, e.g., 'ORD-1001' or 'ORD-1002'.",
            ),
        ],
    ) -> OrderStatusResult:
        """Check the status of an existing customer order."""
        try:
            return order_service.get_order_status(order_id)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
