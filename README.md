# Code Cup Coffee MCP Server

An educational, production-structured Model Context Protocol (MCP) Server for **Code Cup Coffee**, built step-by-step from scratch using Python and the official MCP Python SDK (`mcp==2.3.0`).

## Architecture (Stage 2)

```mermaid
flowchart LR
    Host["MCP Host (Inspector / IDE / LLM App)"]
    Client["MCP Client"]
    Server["app/server.py (MCPServer)"]
    Tools["app/tools/ (Protocol Adapters)"]
    Services["app/services/ (Business Logic)"]

    Host <--> Client
    Client <-->|"JSON-RPC 2.0 over STDIO"| Server
    Server --> Tools
    Tools --> Services
```

### Folder Responsibilities
- `app/server.py` — Initializes `MCPServer`, registers tool modules, and starts the transport.
- `app/tools/` — Thin MCP protocol adapters (`product_tools.py`, `order_tools.py`) defining input/output schemas and translating domain errors into `ToolError`.
- `app/services/` — Pure business logic (`product_service.py`, `order_service.py`) independent of MCP.
- `tests/` — Automated unit and MCP-protocol tests.

## Technology Stack

- **Python**: 3.11+ (verified on Python 3.13.9)
- **MCP SDK**: Official `mcp` Python SDK (`2.3.0`)
- **Validation**: Pydantic v2 (`BaseModel`, `Field`)
- **Protocol**: JSON-RPC 2.0 over STDIO
- **Testing**: `unittest` + MCP Inspector (`@modelcontextprotocol/inspector`)

## Installation (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## How to Run & Test

### Run Unit & Protocol Tests
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Test with MCP Inspector
```powershell
npx @modelcontextprotocol/inspector C:\Users\asus\Desktop\code-cup-coffee-mcp\.venv\Scripts\python.exe -m app.server
```

## Available Tools (Stage 2)

| Tool | Description |
| :--- | :--- |
| `ping` | Health-check tool to verify connectivity |
| `get_coffee_menu` | Retrieve the menu, optionally filtered by category and stock status |
| `search_coffee_products` | Search products by keyword across name, category, and description |
| `get_product_details` | Get full details for a single product by ID |
| `calculate_order_total` | Calculate itemized subtotal, tax, and total for an order |
| `check_order_status` | Look up customer order status by order ID (`ORD-1001`, `ORD-1002`, `ORD-1003`) |
