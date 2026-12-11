"""LLM provider client and MCP-to-LLM tool schema adapter.

Uses an OpenAI-compatible Chat Completions HTTP API via Python's standard
library so it works with OpenAI, OpenRouter, Groq, or local Ollama without
extra dependencies.
"""

from dataclasses import dataclass
import json
import os
from typing import Any, Protocol
import urllib.error
import urllib.request


@dataclass
class LLMToolCall:
    """Normalized tool call requested by an LLM."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class LLMResponse:
    """Normalized response from an LLM provider."""

    content: str | None
    tool_calls: list[LLMToolCall]


class LLMProvider(Protocol):
    """Protocol for any chat-completion model supporting tool calling."""

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        """Send conversation messages and tool schemas to the model."""


def mcp_tools_to_openai_schemas(mcp_tools: list[Any]) -> list[dict[str, Any]]:
    """Convert discovered MCP Tool definitions into OpenAI function-calling schemas."""
    schemas: list[dict[str, Any]] = []
    for tool in mcp_tools:
        schemas.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.input_schema
                    or {"type": "object", "properties": {}},
                },
            }
        )
    return schemas


class OpenAICompatibleLLM:
    """Client for OpenAI-compatible `/chat/completions` endpoints."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = (
            base_url
            or os.environ.get("LLM_BASE_URL")
            or "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = model or os.environ.get("LLM_MODEL") or "gpt-4o-mini"
        self.timeout_seconds = timeout_seconds

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        """Call `/chat/completions` with tool definitions and parse tool calls."""
        if not self.api_key and "localhost" not in self.base_url and "127.0.0.1" not in self.base_url:
            raise RuntimeError(
                "Missing LLM_API_KEY (or OPENAI_API_KEY). Set it in your environment "
                "or point LLM_BASE_URL to a local server like Ollama."
            )

        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
        }
        body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"LLM API HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM API connection failed: {exc.reason}") from exc

        message = data["choices"][0]["message"]
        parsed_calls: list[LLMToolCall] = []
        for tc in message.get("tool_calls") or []:
            raw_args = tc["function"].get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except json.JSONDecodeError:
                args = {"_raw_invalid_json": raw_args}
            parsed_calls.append(
                LLMToolCall(
                    id=tc["id"],
                    name=tc["function"]["name"],
                    arguments=args,
                )
            )

        return LLMResponse(
            content=message.get("content"),
            tool_calls=parsed_calls,
        )


class LocalDemoLLM:
    """Offline rule-based LLM simulator for testing MCP tool calling without an API key."""

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        """Simulate model tool selection based on the latest user or tool message."""
        last_msg = messages[-1]

        # If the previous message was a tool result, summarize it for the user
        if last_msg["role"] == "tool":
            tool_name = last_msg.get("name", "tool")
            data = json.loads(last_msg["content"])
            if data.get("is_error"):
                return LLMResponse(
                    content=f"I hit an issue calling `{tool_name}`: {data.get('error')}",
                    tool_calls=[],
                )
            return LLMResponse(
                content=f"[Via `{tool_name}`]\n{json.dumps(data, indent=2)}",
                tool_calls=[],
            )

        text = (last_msg.get("content") or "").lower()
        available = {t["function"]["name"] for t in tools}

        if "sales" in text and "get_sales_report" in available:
            call = LLMToolCall(id="demo_1", name="get_sales_report", arguments={})
        elif ("top" in text or "best" in text) and "get_top_selling_products" in available:
            call = LLMToolCall(id="demo_1", name="get_top_selling_products", arguments={"limit": 3})
        elif ("inventory" in text or "stock" in text) and "get_inventory_status" in available:
            call = LLMToolCall(
                id="demo_1",
                name="get_inventory_status",
                arguments={"low_stock_only": "low" in text},
            )
        elif "ord-" in text and "check_order_status" in available:
            order_id = next((w.strip(".,!?") for w in text.split() if w.startswith("ord-")), "ORD-1001")
            call = LLMToolCall(
                id="demo_1",
                name="check_order_status",
                arguments={"order_id": order_id.upper()},
            )
        elif "search" in text and "search_coffee_products" in available:
            keyword = text.split("search", 1)[1].strip() or "espresso"
            call = LLMToolCall(
                id="demo_1",
                name="search_coffee_products",
                arguments={"query": keyword},
            )
        elif "menu" in text and "get_coffee_menu" in available:
            call = LLMToolCall(id="demo_1", name="get_coffee_menu", arguments={})
        else:
            return LLMResponse(
                content=(
                    "Demo mode (no API key): try asking about 'menu', 'search espresso', "
                    "'status ORD-1001', 'sales report', 'top selling', or 'low stock inventory'."
                ),
                tool_calls=[],
            )

        return LLMResponse(content=None, tool_calls=[call])
