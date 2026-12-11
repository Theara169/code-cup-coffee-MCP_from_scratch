"""Inventory MCP tools for Code Cup Coffee."""

from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from app.database.connection import DatabaseError
from app.security.authorization import authorize_tool
from app.services import sales_service
from app.services.sales_service import InventoryReportResult


def register_inventory_tools(mcp: MCPServer) -> None:
    """Register inventory inspection tools on the MCPServer."""

    @mcp.tool(
        description=(
            "Retrieve current inventory quantities and reorder alerts for Code Cup Coffee. "
            "Set low_stock_only=true to show only items at or below reorder level."
        )
    )
    async def get_inventory_status(
        low_stock_only: Annotated[
            bool,
            Field(
                default=False,
                description="Set true to filter only items needing reorder.",
            ),
        ] = False,
    ) -> InventoryReportResult:
        """Return current inventory levels from the database."""
        authorize_tool("get_inventory_status")
        try:
            return sales_service.get_inventory_status(low_stock_only=low_stock_only)
        except (ValueError, DatabaseError) as exc:
            raise ToolError(str(exc)) from exc
