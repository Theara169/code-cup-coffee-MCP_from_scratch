# Code Cup Coffee MCP Server

An educational, production-structured Model Context Protocol (MCP) Server for **Code Cup Coffee**, built step-by-step from scratch using Python and the official MCP Python SDK.

## Architecture (Stage 1)

```mermaid
flowchart LR
    Host["MCP Host (e.g., VS Code / Claude / MCP Inspector)"]
    Client["MCP Client (Protocol Session)"]
    Server["MCP Server (app/server.py)"]

    Host <--> Client
    Client <-->|"JSON-RPC 2.0 over STDIO"| Server
```

## Technology Stack

- **Python**: 3.11+ (verified on Python 3.13.9)c
- **MCP SDK**: Official `mcp` Python SDK (`2.3.0`)
- **Protocol**: JSON-RPC 2.0 over STDIO (Stage 1)
- **Testing**: MCP Inspector (`@modelcontextprotocol/inspector`)

## Installation (Windows PowerShell)

```powershell
# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

## How to Run the Server

> **Note:** An MCP Server using `stdio` transport waits for JSON-RPC messages on `stdin` and writes responses to `stdout`. Running it directly in a terminal will appear to hang while it listens for a client.

```powershell
.\.venv\Scripts\python.exe -m app.server
```

## How to Test with MCP Inspector

```powershell
npx @modelcontextprotocol/inspector .\.venv\Scripts\python.exe -m app.server
```

## Available Tools (Stage 1)

- `ping()` — Minimal health-check tool to verify capability negotiation, tool discovery (`tools/list`), and tool execution (`tools/call`).
