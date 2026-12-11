"""Tests for Stage 7 CoffeeAssistant (multi-step tool calling & error recovery)."""

import json
import unittest
from typing import Any

from app.assistant.coffee_assistant import CoffeeAssistant
from app.assistant.llm_client import LLMResponse, LLMToolCall
from app.client.coffee_client import CoffeeMCPClient


class FakeMultiStepLLM:
    """Deterministic LLM double that simulates multi-step tool calling and error recovery."""

    def __init__(self) -> None:
        self.step = 0
        self.seen_tool_results: list[dict[str, Any]] = []

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        self.step += 1
        tool_names = {t["function"]["name"] for t in tools}
        assert "calculate_order_total" in tool_names

        if self.step == 1:
            return LLMResponse(
                content=None,
                tool_calls=[
                    LLMToolCall(
                        id="call_1",
                        name="search_coffee_products",
                        arguments={"query": "matcha"},
                    )
                ],
            )
        if self.step == 2:
            # Deliberately try ordering the out-of-stock matcha to test error recovery
            return LLMResponse(
                content=None,
                tool_calls=[
                    LLMToolCall(
                        id="call_2",
                        name="calculate_order_total",
                        arguments={"items": [{"product_id": "cld-02", "quantity": 1}]},
                    )
                ],
            )
        if self.step == 3:
            last_tool_msg = json.loads(messages[-1]["content"])
            self.seen_tool_results.append(last_tool_msg)
            assert last_tool_msg.get("is_error") is True
            # Recover by ordering Double Espresso instead
            return LLMResponse(
                content=None,
                tool_calls=[
                    LLMToolCall(
                        id="call_3",
                        name="calculate_order_total",
                        arguments={
                            "items": [{"product_id": "esp-01", "quantity": 2}],
                            "tax_rate": 0.08,
                        },
                    )
                ],
            )

        final_tool_msg = json.loads(messages[-1]["content"])
        self.seen_tool_results.append(final_tool_msg)
        return LLMResponse(
            content=f"Iced Matcha Latte is out of stock, so 2x Double Espresso is ${final_tool_msg['total']:.2f}.",
            tool_calls=[],
        )


class TestCoffeeAssistant(unittest.IsolatedAsyncioTestCase):
    """End-to-end test of CoffeeAssistant over real CoffeeMCPClient."""

    async def test_multistep_tool_calling_and_error_recovery(self) -> None:
        fake_llm = FakeMultiStepLLM()
        async with CoffeeMCPClient() as client:
            assistant = CoffeeAssistant(mcp_client=client, llm=fake_llm, max_steps=6)
            answer = await assistant.ask("Order 1 matcha, or 2 double espressos if out.")

        self.assertIn("$7.56", answer)
        self.assertEqual(fake_llm.step, 4)
        self.assertTrue(fake_llm.seen_tool_results[0]["is_error"])
        self.assertEqual(fake_llm.seen_tool_results[1]["total"], 7.56)


if __name__ == "__main__":
    unittest.main()
