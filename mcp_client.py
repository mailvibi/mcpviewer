"""
Async MCP client that runs in a background thread.
Communicates with tkinter via thread-safe queues.
"""
import asyncio
import json
import queue
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamablehttp_client


class TransportType(Enum):
    STDIO = "stdio"
    SSE = "sse"
    HTTP = "streamable-http"


@dataclass
class ConnectionConfig:
    transport: TransportType = TransportType.STDIO
    command: str = ""
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    url: str = ""
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class McpEvent:
    kind: str          # "connected", "disconnected", "error", "notification", "log"
    data: Any = None


class McpClient:
    """Runs an asyncio event loop in a daemon thread; exposes sync-callable methods."""

    def __init__(self, event_cb: Callable[[McpEvent], None]):
        self._event_cb = event_cb
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._session: Optional[ClientSession] = None
        self._task: Optional[asyncio.Task] = None
        self._cmd_queue: asyncio.Queue = None   # created inside loop
        self._thread: Optional[threading.Thread] = None
        self._connected = False

    # ------------------------------------------------------------------ #
    # Public API (called from tkinter main thread)                        #
    # ------------------------------------------------------------------ #

    def connect(self, cfg: ConnectionConfig):
        if self._thread and self._thread.is_alive():
            self.disconnect()
        self._thread = threading.Thread(
            target=self._run, args=(cfg,), daemon=True
        )
        self._thread.start()

    def disconnect(self):
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(self._stop(), self._loop)

    def is_connected(self) -> bool:
        return self._connected

    def list_tools(self) -> "asyncio.Future":
        return self._submit(self._do_list_tools())

    def call_tool(self, name: str, arguments: dict) -> "asyncio.Future":
        return self._submit(self._do_call_tool(name, arguments))

    def list_resources(self) -> "asyncio.Future":
        return self._submit(self._do_list_resources())

    def read_resource(self, uri: str) -> "asyncio.Future":
        return self._submit(self._do_read_resource(uri))

    def list_prompts(self) -> "asyncio.Future":
        return self._submit(self._do_list_prompts())

    def get_prompt(self, name: str, arguments: dict) -> "asyncio.Future":
        return self._submit(self._do_get_prompt(name, arguments))

    def ping(self) -> "asyncio.Future":
        return self._submit(self._do_ping())

    def get_server_info(self) -> "asyncio.Future":
        return self._submit(self._do_get_server_info())

    # ------------------------------------------------------------------ #
    # Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _submit(self, coro) -> "asyncio.Future":
        if not self._loop:
            f = asyncio.Future()
            f.set_exception(RuntimeError("Not connected"))
            return f
        return asyncio.run_coroutine_threadsafe(coro, self._loop)

    def _emit(self, event: McpEvent):
        try:
            self._event_cb(event)
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # Async internals                                                     #
    # ------------------------------------------------------------------ #

    def _run(self, cfg: ConnectionConfig):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._connect(cfg))
        except Exception as exc:
            self._emit(McpEvent("error", str(exc)))
        finally:
            self._connected = False
            self._session = None
            self._emit(McpEvent("disconnected"))
            self._loop.close()
            self._loop = None

    async def _connect(self, cfg: ConnectionConfig):
        try:
            if cfg.transport == TransportType.STDIO:
                params = StdioServerParameters(
                    command=cfg.command,
                    args=cfg.args,
                    env=cfg.env if cfg.env else None,
                )
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as session:
                        await self._session_lifecycle(session)

            elif cfg.transport == TransportType.SSE:
                sse_url = cfg.url
                if not sse_url.startswith(("http://", "https://")):
                    sse_url = "http://" + sse_url
                if not sse_url.rstrip("/").endswith("/sse"):
                    sse_url = sse_url.rstrip("/") + "/sse"
                async with sse_client(
                    url=sse_url,
                    headers=cfg.headers,
                ) as (read, write):
                    async with ClientSession(read, write) as session:
                        await self._session_lifecycle(session)

            elif cfg.transport == TransportType.HTTP:
                async with streamablehttp_client(
                    url=cfg.url,
                    headers=cfg.headers,
                ) as (read, write, _):
                    async with ClientSession(read, write) as session:
                        await self._session_lifecycle(session)

        except Exception as exc:
            self._emit(McpEvent("error", str(exc)))

    async def _session_lifecycle(self, session: ClientSession):
        self._session = session
        init_result = await session.initialize()
        self._connected = True

        # Gather server info from initialize result
        server_info = init_result.serverInfo.model_dump() if init_result.serverInfo else {}
        capabilities = init_result.capabilities.model_dump() if init_result.capabilities else {}
        info = {"server_info": server_info, "capabilities": capabilities}
        self._emit(McpEvent("connected", info))

        # Keep alive until cancelled
        self._stop_event = asyncio.Event()
        await self._stop_event.wait()

    async def _stop(self):
        if hasattr(self, "_stop_event"):
            self._stop_event.set()

    # ---- RPC wrappers ------------------------------------------------- #

    async def _do_list_tools(self):
        if not self._session:
            raise RuntimeError("Not connected")
        result = await self._session.list_tools()
        return [t.model_dump() for t in result.tools]

    async def _do_call_tool(self, name: str, arguments: dict):
        if not self._session:
            raise RuntimeError("Not connected")
        result = await self._session.call_tool(name, arguments)
        return result.model_dump()

    async def _do_list_resources(self):
        if not self._session:
            raise RuntimeError("Not connected")
        result = await self._session.list_resources()
        return [r.model_dump() for r in result.resources]

    async def _do_read_resource(self, uri: str):
        if not self._session:
            raise RuntimeError("Not connected")
        result = await self._session.read_resource(uri)
        return result.model_dump()

    async def _do_list_prompts(self):
        if not self._session:
            raise RuntimeError("Not connected")
        result = await self._session.list_prompts()
        return [p.model_dump() for p in result.prompts]

    async def _do_get_prompt(self, name: str, arguments: dict):
        if not self._session:
            raise RuntimeError("Not connected")
        result = await self._session.get_prompt(name, arguments)
        return result.model_dump()

    async def _do_ping(self):
        if not self._session:
            raise RuntimeError("Not connected")
        await self._session.send_ping()
        return {"status": "pong"}

    async def _do_get_server_info(self):
        if not self._session:
            raise RuntimeError("Not connected")
        caps = await self._session.get_server_capabilities()
        return {
            "capabilities": caps.model_dump() if caps else {},
        }
