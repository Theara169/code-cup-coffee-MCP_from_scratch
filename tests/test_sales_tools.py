"""Tests for Stage 5 sales/inventory services and MCP tools."""

import sys
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.services import sales_service
from scripts.seed_database import ensure_database_initialized


class TestSalesAndInventoryService(unittest.TestCase):
    """Unit tests for SQLite-backed sales and inventory analytics."""

    @classmethod
    def setUpClass(cls) -> None:
        ensure_database_initialized()

    def test_sales_report(self) -> None:
        report = sales_service.get_sales_report()
        self.assertGreaterEqual(report.total_orders, 4)
        self.assertGreater(report.total_revenue, 0)
        self.assertGreater(len(report.revenue_by_category), 0)

    def test_top_selling_products(self) -> None:
        top = sales_service.get_top_selling_products(limit=3)
        self.assertLessEqual(len(top.products), 3)
        self.assertEqual(top.products[0].product_id, "cld-01")

        with self.assertRaises(ValueError):
            sales_service.get_top_selling_products(limit=0)

    def test_inventory_status(self) -> None:
        all_inv = sales_service.get_inventory_status(low_stock_only=False)
        self.assertGreaterEqual(all_inv.total_items, 6)

        low_inv = sales_service.get_inventory_status(low_stock_only=True)
        self.assertTrue(all(item.needs_reorder for item in low_inv.items))
        low_ids = {item.product_id for item in low_inv.items}
        self.assertIn("cld-02", low_ids)
        self.assertIn("pst-01", low_ids)


class TestSalesAndInventoryMCPTools(unittest.IsolatedAsyncioTestCase):
    """End-to-end MCP STDIO protocol tests for sales and inventory tools."""

    async def test_sales_and_inventory_tools_over_stdio(self) -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.server"],
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                tools = await session.list_tools()
                names = {t.name for t in tools.tools}
                for expected in (
                    "get_sales_report",
                    "get_top_selling_products",
                    "get_inventory_status",
                ):
                    self.assertIn(expected, names)

                sales_call = await session.call_tool("get_sales_report", {})
                self.assertFalse(sales_call.is_error)
                self.assertGreaterEqual(
                    sales_call.structured_content["total_orders"], 4
                )

                top_call = await session.call_tool(
                    "get_top_selling_products", {"limit": 2}
                )
                self.assertFalse(top_call.is_error)
                self.assertEqual(len(top_call.structured_content["products"]), 2)

                inv_call = await session.call_tool(
                    "get_inventory_status", {"low_stock_only": True}
                )
                self.assertFalse(inv_call.is_error)
                self.assertGreaterEqual(
                    inv_call.structured_content["total_items"], 2
                )


if __name__ == "__main__":
    unittest.main()
