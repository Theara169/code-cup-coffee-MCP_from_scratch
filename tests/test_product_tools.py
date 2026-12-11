"""Tests for product service and product MCP tools."""

import sys
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.services import product_service


class TestProductService(unittest.TestCase):
    """Unit tests for pure product business logic."""

    def test_list_menu_all_and_filtered(self) -> None:
        full_menu = product_service.list_menu()
        self.assertGreaterEqual(full_menu.total_items, 6)

        espresso_menu = product_service.list_menu(category="espresso")
        self.assertEqual(espresso_menu.category_filter, "espresso")
        self.assertTrue(all(p.category == "espresso" for p in espresso_menu.items))

        in_stock_only = product_service.list_menu(include_out_of_stock=False)
        self.assertTrue(all(p.in_stock for p in in_stock_only.items))

    def test_search_products_valid_and_empty(self) -> None:
        result = product_service.search_products("espresso")
        self.assertGreaterEqual(result.matches, 1)

        with self.assertRaises(ValueError):
            product_service.search_products("   ")

    def test_get_product_by_id(self) -> None:
        product = product_service.get_product_by_id("esp-01")
        self.assertEqual(product.name, "Double Espresso")

        with self.assertRaises(ValueError):
            product_service.get_product_by_id("nonexistent-99")


class TestProductMCPTools(unittest.IsolatedAsyncioTestCase):
    """End-to-end MCP STDIO protocol tests for product tools."""

    async def test_product_tools_over_stdio(self) -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.server"],
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                tools_result = await session.list_tools()
                tool_map = {t.name: t for t in tools_result.tools}

                for expected in (
                    "get_coffee_menu",
                    "search_coffee_products",
                    "get_product_details",
                ):
                    self.assertIn(expected, tool_map)
                    self.assertIsNotNone(tool_map[expected].output_schema)

                menu_call = await session.call_tool(
                    "get_coffee_menu", {"category": "cold", "include_out_of_stock": False}
                )
                self.assertFalse(menu_call.is_error)
                self.assertEqual(menu_call.structured_content["total_items"], 1)

                missing_call = await session.call_tool(
                    "get_product_details", {"product_id": "invalid-id"}
                )
                self.assertTrue(missing_call.is_error)


if __name__ == "__main__":
    unittest.main()
