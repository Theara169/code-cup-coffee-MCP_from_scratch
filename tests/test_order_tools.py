"""Tests for order service and order MCP tools."""

import sys
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.services import order_service
from app.services.order_service import OrderItemRequest


class TestOrderService(unittest.TestCase):
    """Unit tests for pure order business logic."""

    def test_calculate_order_total(self) -> None:
        result = order_service.calculate_order_total(
            items=[
                OrderItemRequest(product_id="esp-01", quantity=2),  # 2 * 3.50 = 7.00
                OrderItemRequest(product_id="pst-01", quantity=1),  # 1 * 4.25 = 4.25
            ],
            tax_rate=0.08,
        )
        self.assertEqual(result.subtotal, 11.25)
        self.assertEqual(result.tax_amount, 0.90)
        self.assertEqual(result.total, 12.15)

    def test_calculate_order_out_of_stock_fails(self) -> None:
        with self.assertRaises(ValueError):
            order_service.calculate_order_total(
                items=[OrderItemRequest(product_id="cld-02", quantity=1)]
            )

    def test_get_order_status(self) -> None:
        status = order_service.get_order_status("ord-1001")
        self.assertEqual(status.order_id, "ORD-1001")
        self.assertEqual(status.status, "ready_for_pickup")

        with self.assertRaises(ValueError):
            order_service.get_order_status("ORD-9999")


class TestOrderMCPTools(unittest.IsolatedAsyncioTestCase):
    """End-to-end MCP STDIO protocol tests for order tools."""

    async def test_order_tools_over_stdio(self) -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.server"],
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                tools_result = await session.list_tools()
                tool_names = {t.name for t in tools_result.tools}
                self.assertIn("calculate_order_total", tool_names)
                self.assertIn("check_order_status", tool_names)

                calc_call = await session.call_tool(
                    "calculate_order_total",
                    {
                        "items": [{"product_id": "esp-01", "quantity": 2}],
                        "tax_rate": 0.10,
                    },
                )
                self.assertFalse(calc_call.is_error)
                self.assertEqual(calc_call.structured_content["subtotal"], 7.0)
                self.assertEqual(calc_call.structured_content["total"], 7.7)

                status_call = await session.call_tool(
                    "check_order_status", {"order_id": "ORD-1002"}
                )
                self.assertFalse(status_call.is_error)
                self.assertEqual(status_call.structured_content["status"], "preparing")

                bad_order = await session.call_tool(
                    "check_order_status", {"order_id": "ORD-0000"}
                )
                self.assertTrue(bad_order.is_error)


if __name__ == "__main__":
    unittest.main()
