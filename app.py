"""
Main application window — orchestrates sidebar, tabs, status bar,
and the background MCP client thread.
"""
import json
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Optional

from mcp_client import ConnectionConfig, McpClient, McpEvent, TransportType
from ui.console_tab import ConsoleTab
from ui.ping_tab import PingTab
from ui.prompts_tab import PromptsTab
from ui.resources_tab import ResourcesTab
from ui.sidebar import Sidebar
from ui.theme import (
    BG, BG2, BORDER, FG2, ACCENT,
    apply_theme,
)
from ui.tools_tab import ToolsTab
from ui.widgets import StatusBar


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MCP Inspector")
        self.geometry("1280x800")
        self.minsize(900, 600)

        apply_theme(self)
        self._client: Optional[McpClient] = None
        self._capabilities: dict = {}

        self._build_layout()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ #
    # Layout                                                              #
    # ------------------------------------------------------------------ #

    def _build_layout(self):
        # Root pane: sidebar | main
        root_pane = ttk.PanedWindow(self, orient="horizontal")
        root_pane.pack(fill="both", expand=True)

        # Sidebar
        self._sidebar = Sidebar(
            root_pane,
            on_connect=self._on_connect,
            on_disconnect=self._on_disconnect,
        )
        root_pane.add(self._sidebar, weight=0)
        # Hint at sidebar width via internal sash position later
        self.after(50, lambda: root_pane.sashpos(0, 280))

        # Right side: notebook + status bar
        right = ttk.Frame(root_pane)
        root_pane.add(right, weight=1)

        self._notebook = ttk.Notebook(right)
        self._notebook.pack(fill="both", expand=True)

        self._status_bar = StatusBar(right)
        self._status_bar.pack(fill="x", side="bottom")

        self._build_tabs()

    def _build_tabs(self):
        nb = self._notebook

        self._tools_tab = ToolsTab(
            nb,
            on_list_tools=self._list_tools,
            on_call_tool=self._call_tool,
        )
        nb.add(self._tools_tab, text="  Tools  ")

        self._resources_tab = ResourcesTab(
            nb,
            on_list=self._list_resources,
            on_read=self._read_resource,
        )
        nb.add(self._resources_tab, text="  Resources  ")

        self._prompts_tab = PromptsTab(
            nb,
            on_list=self._list_prompts,
            on_get=self._get_prompt,
        )
        nb.add(self._prompts_tab, text="  Prompts  ")

        self._ping_tab = PingTab(
            nb,
            on_ping=self._ping,
            on_server_info=self._get_server_info,
        )
        nb.add(self._ping_tab, text="  Ping  ")

        self._console_tab = ConsoleTab(nb)
        nb.add(self._console_tab, text="  Console  ")

    # ------------------------------------------------------------------ #
    # Connection management                                               #
    # ------------------------------------------------------------------ #

    def _on_connect(self, cfg_dict: dict):
        transport_str = cfg_dict.get("transport", "stdio")
        transport_map = {
            "stdio": TransportType.STDIO,
            "sse":   TransportType.SSE,
            "http":  TransportType.HTTP,
        }

        cfg = ConnectionConfig(
            transport=transport_map.get(transport_str, TransportType.STDIO),
            command=cfg_dict.get("command", ""),
            args=cfg_dict.get("args", []),
            env=cfg_dict.get("env", {}),
            url=cfg_dict.get("url", ""),
            headers=cfg_dict.get("headers", {}),
        )

        if transport_str == "stdio" and not cfg.command:
            messagebox.showerror("Configuration Error", "Command is required for STDIO transport.")
            return
        if transport_str in ("sse", "http") and not cfg.url:
            messagebox.showerror("Configuration Error", "URL is required for this transport.")
            return

        self._status_bar.set_connecting()
        self._sidebar.set_enabled(False)
        self._console_tab.log_event("request", f"Connecting via {transport_str.upper()}", cfg_dict)

        self._client = McpClient(event_cb=self._on_mcp_event)
        self._client.connect(cfg)

    def _on_disconnect(self):
        if self._client:
            self._client.disconnect()
        self._set_disconnected()

    def _set_disconnected(self):
        self._status_bar.set_disconnected()
        self._sidebar.set_connected(False)
        self._sidebar.set_enabled(True)
        self._ping_tab.set_enabled(False)
        self._tools_tab.clear()
        self._resources_tab.clear()
        self._prompts_tab.clear()
        self._capabilities = {}

    # ------------------------------------------------------------------ #
    # MCP event handling (called from background thread → schedule on UI) #
    # ------------------------------------------------------------------ #

    def _on_mcp_event(self, event: McpEvent):
        # Thread-safe: schedule on tkinter main loop
        self.after(0, self._handle_event, event)

    def _handle_event(self, event: McpEvent):
        kind = event.kind

        if kind == "connected":
            data = event.data or {}
            server_info = data.get("server_info", {})
            caps = data.get("capabilities", {})
            self._capabilities = caps

            name = server_info.get("name", "")
            version = server_info.get("version", "")
            label = f"{name} {version}".strip() or "MCP Server"

            self._status_bar.set_connected(label)
            self._sidebar.set_connected(True)
            self._sidebar.set_enabled(True)
            self._ping_tab.set_enabled(True)
            self._ping_tab.set_server_info(data)

            self._console_tab.log_event("response", "Connected", data)

            # Auto-load capabilities
            if caps.get("tools"):
                self._list_tools()
            if caps.get("resources"):
                self._list_resources()
            if caps.get("prompts"):
                self._list_prompts()

        elif kind == "disconnected":
            self._set_disconnected()
            self._console_tab.log_event("notification", "Disconnected")

        elif kind == "error":
            msg = str(event.data or "Unknown error")
            self._status_bar.set_error(msg[:80])
            self._sidebar.set_enabled(True)
            self._console_tab.log_event("error", f"Error: {msg}")

        elif kind == "notification":
            self._console_tab.log_notification(
                event.data.get("method", "notification"), event.data
            )

    # ------------------------------------------------------------------ #
    # MCP operations — delegate to client, marshal callbacks onto UI thread
    # ------------------------------------------------------------------ #

    def _run_async(self, future, method: str, callback: Optional[Callable]):
        def _check():
            if future.done():
                exc = future.exception()
                if callback:
                    if exc:
                        self._console_tab.log_response(method, error=str(exc))
                        self.after(0, callback, None, str(exc))
                    else:
                        result = future.result()
                        self._console_tab.log_response(method, result=result)
                        self.after(0, callback, result, None)
            else:
                self.after(50, _check)
        self._console_tab.log_request(method)
        self.after(50, _check)

    # Tools ------------------------------------------------------------ #

    def _list_tools(self):
        if not self._client or not self._client.is_connected():
            return
        fut = self._client.list_tools()
        self._run_async(fut, "tools/list",
                        lambda r, e: self._tools_tab.set_tools(r or []) if not e else None)

    def _call_tool(self, name: str, arguments: dict, callback: Callable):
        if not self._client:
            return
        fut = self._client.call_tool(name, arguments)
        self._run_async(fut, f"tools/call:{name}", callback)

    # Resources -------------------------------------------------------- #

    def _list_resources(self):
        if not self._client or not self._client.is_connected():
            return
        fut = self._client.list_resources()
        self._run_async(fut, "resources/list",
                        lambda r, e: self._resources_tab.set_resources(r or []) if not e else None)

    def _read_resource(self, uri: str, callback: Callable):
        if not self._client:
            return
        fut = self._client.read_resource(uri)
        self._run_async(fut, f"resources/read:{uri}", callback)

    # Prompts ---------------------------------------------------------- #

    def _list_prompts(self):
        if not self._client or not self._client.is_connected():
            return
        fut = self._client.list_prompts()
        self._run_async(fut, "prompts/list",
                        lambda r, e: self._prompts_tab.set_prompts(r or []) if not e else None)

    def _get_prompt(self, name: str, arguments: dict, callback: Callable):
        if not self._client:
            return
        fut = self._client.get_prompt(name, arguments)
        self._run_async(fut, f"prompts/get:{name}", callback)

    # Ping / Info ------------------------------------------------------ #

    def _ping(self, callback: Callable):
        if not self._client:
            return
        fut = self._client.ping()
        self._run_async(fut, "ping", callback)

    def _get_server_info(self, callback: Callable):
        if not self._client:
            return
        fut = self._client.get_server_info()
        self._run_async(fut, "server/info", callback)

    # ------------------------------------------------------------------ #
    # Close                                                               #
    # ------------------------------------------------------------------ #

    def _on_close(self):
        if self._client:
            self._client.disconnect()
        self.destroy()
