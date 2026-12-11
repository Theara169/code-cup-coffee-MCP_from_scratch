"""Sales analytics MCP tools for Code Cup Coffee."""

from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from app.database.connection import DatabaseError
from app.security.authorization import authorize_tool
from app.services import sales_service
from app.services.sales_service import SalesReportResult, TopSellingResult


def register_sales_tools(mcp: MCPServer) -> None:
    """Register sales reporting tools on the MCPServer."""

    @mcp.tool(
        description=(
            "Retrieve an aggregated sales report including total orders, total revenue, "
            "average order value, and revenue breakdown by category."
        )
    )
    async def get_sales_report() -> SalesReportResult:
        """Return aggregated business sales metrics."""
        authorize_tool("get_sales_report")
        try:
            return sales_service.get_sales_report()
        except (ValueError, DatabaseError) as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool(
        description="Retrieve the top-selling Code Cup Coffee products ranked by units sold."
    )
    async def get_top_selling_products(
        limit: Annotated[
            int,
            Field(
                default=5,
                ge=1,
                le=20,
                description="Maximum number of top products to return (1-20).",
            ),
        ] = 5,
    ) -> TopSellingResult:
        """Return top-selling products and their gross revenue."""
        authorize_tool("get_top_selling_products")
        try:
            return sales_service.get_top_selling_products(limit=limit)
        except (ValueError, DatabaseError) as exc:
            raise ToolError(str(exc)) from exc
