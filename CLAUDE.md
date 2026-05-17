# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

MCP Inspector — a desktop GUI app for interactively exploring and testing MCP (Model Context Protocol) servers. Built with Python/tkinter and the `mcp` SDK.

## Running the app

```bash
# Set up environment (first time)
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt

# Run
python3 main.py
```

## Building a standalone executable

Requires PyInstaller (install once from `requirements-dev.txt`):

```bash
source env/bin/activate
pip install -r requirements-dev.txt
pyinstaller mcpviewer.spec
```

The single-file executable is written to `dist/mcpviewer`. The spec uses `collect_all` for `mcp`, `anyio`, `pydantic`, and `pydantic_settings` to pull in all their dynamic submodules; if new hidden-import errors appear at runtime, add the missing package to that list in `mcpviewer.spec`.

## Testing with the example server

The included `example_server.py` exposes sample tools, resources, and prompts via STDIO. To connect:
1. Launch the app (`python3 main.py`)
2. In the sidebar, set Transport = STDIO, Command = `python3`, Args = `example_server.py`
3. Click Connect

For SSE/HTTP servers, provide the URL directly (the client auto-appends `/sse` if missing for SSE transport).

## Architecture

**Thread model**: `McpClient` (`mcp_client.py`) runs an asyncio event loop in a daemon thread. All MCP operations are submitted via `asyncio.run_coroutine_threadsafe` and return `concurrent.futures.Future` objects. The `App` class polls these futures with `self.after(50, ...)` callbacks to stay on the tkinter main thread — never call tkinter from the background thread.

**Event flow**: `McpClient` emits `McpEvent` objects via a callback → `App._on_mcp_event` schedules them onto the UI thread via `self.after(0, ...)` → `App._handle_event` dispatches to the appropriate tab or status bar.

**Layer separation**:
- `mcp_client.py` — pure async MCP logic, no tkinter imports
- `app.py` — orchestrates layout and wires the client to the UI; owns connection state and `_capabilities` dict
- `ui/` — individual tab and widget modules, each receives callbacks from `App` and calls them for user actions

**UI modules**:
- `ui/sidebar.py` — connection config panel (transport selector, STDIO/URL config, env/headers editors)
- `ui/tools_tab.py`, `ui/resources_tab.py`, `ui/prompts_tab.py` — MCP capability tabs
- `ui/ping_tab.py` — ping and server info display
- `ui/console_tab.py` — request/response log
- `ui/theme.py` — all color constants and ttk style definitions (Catppuccin-inspired dark theme)
- `ui/widgets.py` — reusable widgets: `ScrolledText`, `JsonView`, `StatusBar`, `CollapsibleFrame`, `KeyValueEditor`

**Auto-loading**: On successful connection, `App._handle_event` checks `capabilities` and automatically calls `list_tools`, `list_resources`, and `list_prompts` for whichever are advertised.

**Async callback convention**: All MCP operations that return results go through `App._run_async`, which polls the `concurrent.futures.Future` every 50 ms and then calls `callback(result, error)` on the UI thread — exactly two positional args, one of which is always `None`. Tab widgets receive these callbacks via their constructor `on_*` parameters and must match this signature.

**`DynamicForm`** (`ui/tools_tab.py`): builds a live input form from a JSON Schema `properties` dict. Used by `ToolsTab` to render tool arguments; reuse it if other tabs need schema-driven forms.
