"""AI Business Assistant for Code Cup Coffee (Stage 7: LLM + MCP).

Connects an LLM (which selects tools and synthesizes answers) to the
Code Cup Coffee MCP Server (which standardizes tool discovery and execution).

Run interactively:
    python -m app.assistant.coffee_assistant
"""

import json
import os
import sys
from typing import Any

import anyio
from mcp import MCPError

from app.assistant.llm_client import (
    LLMProvider,
    LocalDemoLLM,
    OpenAICompatibleLLM,
    mcp_tools_to_openai_schemas,
)
from app.client.coffee_client import CoffeeMCPClient


class CoffeeAssistant:
    """Conversational AI assistant powered by an LLM and CoffeeMCPClient."""

    def __init__(
        self,
        mcp_client: CoffeeMCPClient,
        llm: LLMProvider,
        max_steps: int = 6,
    ) -> None:
        self.mcp_client = mcp_client
        self.llm = llm
        self.max_steps = max_steps
        self.tool_schemas: list[dict[str, Any]] = []
        self.messages: list[dict[str, Any]] = []

    async def setup(self) -> None:
        """Discover MCP tools and seed system context from MCP resources."""
        mcp_tools = await self.mcp_client.list_tools()
        self.tool_schemas = mcp_tools_to_openai_schemas(mcp_tools)

        business_info = await self.mcp_client.read_resource("coffee://business/info")
        self.messages = [
            {
                "role": "system",
                "content": (
                    "You are the Code Cup Coffee AI Business Assistant. "
                    "Answer questions accurately using ONLY the provided MCP tools "
                    "and business context. If a tool returns an error (such as out-of-stock "
                    "or unknown ID), recover gracefully and explain clearly.\n\n"
                    f"Business Profile:\n{business_info}"
                ),
            }
        ]

    async def _execute_tool_safely(self, name: str, arguments: dict[str, Any]) -> str:
        """Execute an MCP tool and serialize result or error for the LLM."""
        if "_raw_invalid_json" in arguments:
            return json.dumps(
                {
                    "is_error": True,
                    "error": "Model produced invalid JSON arguments. Please retry with valid JSON.",
                }
            )

        try:
            result = await self.mcp_client.call_tool(name, arguments)
            if result.is_error:
                error_text = (
                    result.content[0].text if result.content else "Tool execution failed."
                )
                return json.dumps({"is_error": True, "error": error_text})

            if result.structured_content is not None:
                return json.dumps(result.structured_content)
            if result.content:
                return result.content[0].text
            return "{}"
        except MCPError as exc:
            return json.dumps({"is_error": True, "error": str(exc)})

    async def ask(self, user_question: str) -> str:
        """Run a multi-step tool-calling conversation turn for a user question."""
        if not self.messages:
            await self.setup()

        self.messages.append({"role": "user", "content": user_question})

        for _ in range(self.max_steps):
            response = self.llm.chat(self.messages, self.tool_schemas)

            if not response.tool_calls:
                reply = response.content or ""
                self.messages.append({"role": "assistant", "content": reply})
                return reply

            # Record the assistant's tool_calls message in conversation context
            self.messages.append(
                {
                    "role": "assistant",
                    "content": response.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.name,
                                "arguments": json.dumps(tc.arguments),
                            },
                        }
                        for tc in response.tool_calls
                    ],
                }
            )

            # Execute each tool on the MCP Server and feed results back to the LLM
            for tc in response.tool_calls:
                tool_output = await self._execute_tool_safely(tc.name, tc.arguments)
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": tc.name,
                        "content": tool_output,
                    }
                )

        fallback = (
            "I reached the maximum number of tool-calling steps without a final answer."
        )
        self.messages.append({"role": "assistant", "content": fallback})
        return fallback


async def run_interactive_cli() -> None:
    """Run an interactive terminal chat loop with the Code Cup Coffee Assistant."""
    force_demo = "--demo" in sys.argv or os.environ.get("LLM_DEMO_MODE") == "1"
    raw_key = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    has_real_key = bool(raw_key and raw_key != "your_api_key_here")

    if not force_demo and has_real_key:
        llm: LLMProvider = OpenAICompatibleLLM()
        mode_note = f"Connected to {os.environ.get('LLM_MODEL', 'gpt-4o-mini')}"
    else:
        llm = LocalDemoLLM()
        mode_note = "Local Demo Mode (simulated tool selection)"

    async with CoffeeMCPClient() as client:
        assistant = CoffeeAssistant(mcp_client=client, llm=llm)
        await assistant.setup()
        print(f"Code Cup Coffee AI Assistant ready! [{mode_note}]")
        print("Type 'exit' to quit.\n")

        while True:
            try:
                question = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break

            if not question or question.lower() in {"exit", "quit"}:
                print("Goodbye!")
                break

            try:
                answer = await assistant.ask(question)
                print(f"Assistant: {answer}\n")
            except RuntimeError as exc:
                print(f"LLM Error: {exc}\n")


if __name__ == "__main__":
    anyio.run(run_interactive_cli)
