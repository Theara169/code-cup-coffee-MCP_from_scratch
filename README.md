# Code Cup Coffee MCP Server

An educational, production-structured Model Context Protocol (MCP) Server for **Code Cup Coffee**, built step-by-step from scratch using Python and the official MCP Python SDK (`mcp==2.3.0`).

## Architecture (Stage 5)

```mermaid
flowchart LR
    Host["MCP Host (Inspector / IDE / LLM App)"]
    Client["MCP Client"]
    Server["app/server.py (MCPServer)"]
    Tools["app/tools/ (Actions)"]
    Resources["app/resources/ (Read-only Data)"]
    Prompts["app/prompts/ (Workflow Templates)"]
    Services["app/services/ (Business Logic)"]
    DB["app/database/ (Parameterized SQL + Transactions)"]
    SQLite[("SQLite: code_cup_coffee_mcp.db")]

    Host <--> Client
    Client <-->|"JSON-RPC 2.0 over STDIO"| Server
    Server --> Tools
    Server --> Resources
    Server --> Prompts
    Tools --> Services
    Resources --> Services
    Services --> DB
    DB --> SQLite
```

### Folder Responsibilities
- `app/server.py` — Initializes the database, registers tool/resource/prompt modules, and starts the transport.
- `app/config.py` — Reads environment configuration (`COFFEE_DB_PATH`).
- `app/tools/` — Thin MCP protocol adapters (`product_tools.py`, `order_tools.py`, `sales_tools.py`, `inventory_tools.py`).
- `app/resources/` — Read-only MCP data endpoints (`product_resources.py`, `business_resources.py`) using `coffee://` URIs.
- `app/prompts/` — Reusable user-controlled prompt templates (`business_prompts.py`).
- `app/services/` — Pure business logic (`product_service.py`, `order_service.py`, `sales_service.py`, `business_service.py`).
- `app/database/` — Connection/transaction manager (`connection.py`) and parameterized SQL (`queries.py`).
- `app/client/` — Standalone MCP Client (`coffee_client.py`) demonstrating initialization, capability negotiation, and protocol calls.
- `app/assistant/` — AI Business Assistant (`coffee_assistant.py`, `llm_client.py`) connecting an LLM's tool-calling loop to `CoffeeMCPClient`.
- `app/security/` — Authentication, RBAC tool permissions, human-approval gates, and HTTP origin validation (`authorization.py`).
- `scripts/seed_database.py` — Creates the 5-table schema (`products`, `customers`, `orders`, `order_items`, `inventory`) and seeds sample data.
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

### Run the Standalone MCP Client (Stage 6)
```powershell
.\.venv\Scripts\python.exe -m app.client.coffee_client
```

### Run the AI Business Assistant (Stage 7)
Set `LLM_API_KEY` (or run with `--demo` for offline Local Demo Mode):
```powershell
.\.venv\Scripts\python.exe -m app.assistant.coffee_assistant --demo
```

### Run in Streamable HTTP Mode (Stage 9)
```powershell
$env:MCP_TRANSPORT="streamable-http"
$env:MCP_PORT="8000"
.\.venv\Scripts\python.exe -m app.server
```
- Health check: `http://127.0.0.1:8000/health`
- MCP endpoint: `http://127.0.0.1:8000/mcp`

## Deployment (Docker)

```powershell
docker build -t code-cup-coffee-mcp:1.0.0 .
docker run --rm -p 8000:8000 -e REQUIRE_HTTP_AUTH=true -e COFFEE_MANAGER_KEY=your-secret code-cup-coffee-mcp:1.0.0
```
Set `LLM_API_KEY` (or point `LLM_BASE_URL` to a local Ollama instance) and run:
```powershell
.\.venv\Scripts\python.exe -m app.assistant.coffee_assistant
```

## Available Tools (Stage 2)

| Tool | Description |
| :--- | :--- |
| `ping` | Health-check tool to verify connectivity |
| `get_coffee_menu` | Retrieve the menu, optionally filtered by category and stock status |
| `search_coffee_products` | Search products by keyword across name, category, and description |
| `get_product_details` | Get full details for a single product by ID |
| `calculate_order_total` | Calculate itemized subtotal, tax, and total for an order |
| `check_order_status` | Look up customer order status by order ID (`ORD-1001`, `ORD-1002`, `ORD-1003`, `ORD-1004`) |
| `get_sales_report` | Aggregated total orders, revenue, AOV, and category breakdown |
| `get_top_selling_products` | Top-selling products ranked by units sold |
| `get_inventory_status` | Current stock levels and reorder alerts (`low_stock_only` filter) |
| `cancel_order` | Manager-only destructive action; requires `human_approved=true` |

## Database Setup

The server uses Python's built-in `sqlite3` (`data/code_cup_coffee_mcp.db`) and auto-seeds on first startup. You can also reset and re-seed manually:

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_database
```

## Available Resources (Stage 3)

| URI | MIME Type | Description |
| :--- | :--- | :--- |
| `coffee://menu` | `application/json` | Complete Code Cup Coffee menu |
| `coffee://products/{product_id}` | `application/json` | Resource template for a single product (e.g., `coffee://products/esp-01`) |
| `coffee://business/info` | `application/json` | Store profile, hours, address, and contact info |
| `coffee://business/policies` | `text/markdown` | Pickup, refund, allergen, and privacy policies |

## Available Prompts (Stage 4)

| Prompt | Arguments | Purpose |
| :--- | :--- | :--- |
| `customer_support` | `customer_issue`, `order_id` (optional) | Guides policy-compliant customer & order support |
| `sales_analysis` | `focus_period`, `category` (optional) | Multi-turn prompt for pricing & product mix analysis |
| `product_recommendation` | `taste_preference`, `dietary_note` | Barista-style in-stock & allergen-safe recommendations |
| `business_reporting` | `audience` | Executive operational report using business resources |
