"""Ping tab — test server connectivity and show server info."""
import time
import tkinter as tk
from tkinter import ttk
from typing import Callable

from .theme import FG, FG2, ACCENT, ERROR, SUCCESS, WARNING, FONT_SMALL, FONT_NORM
from .widgets import JsonView


class PingTab(ttk.Frame):

    def __init__(self, master, on_ping: Callable, on_server_info: Callable, **kw):
        super().__init__(master, **kw)
        self._on_ping = on_ping
        self._on_server_info = on_server_info
        self._ping_start: float = 0
        self._build()

    def _build(self):
        # Title
        ttk.Label(self, text="Connectivity", font=("Monospace", 11, "bold"),
                  foreground=ACCENT).pack(anchor="w", padx=12, pady=(12, 6))

        # Ping card
        ping_frame = ttk.LabelFrame(self, text="Ping", padding=10)
        ping_frame.pack(fill="x", padx=12, pady=(0, 10))

        btn_row = ttk.Frame(ping_frame)
        btn_row.pack(fill="x")
        self._ping_btn = ttk.Button(btn_row, text="Send Ping",
                                     style="Accent.TButton", command=self._ping,
                                     state="disabled")
        self._ping_btn.pack(side="left")
        self._ping_status = ttk.Label(btn_row, text="", font=FONT_SMALL, foreground=FG2)
        self._ping_status.pack(side="left", padx=10)

        self._ping_hist = ttk.Label(ping_frame, text="", font=FONT_SMALL, foreground=FG2)
        self._ping_hist.pack(anchor="w", pady=(6, 0))

        # Server info card
        info_frame = ttk.LabelFrame(self, text="Server Information", padding=10)
        info_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        btn2_row = ttk.Frame(info_frame)
        btn2_row.pack(fill="x", pady=(0, 6))
        self._info_btn = ttk.Button(btn2_row, text="Refresh Info",
                                     command=self._get_info, state="disabled")
        self._info_btn.pack(side="left")

        self._info_view = JsonView(info_frame)
        self._info_view.pack(fill="both", expand=True)

    def _ping(self):
        self._ping_start = time.perf_counter()
        self._ping_status.configure(text="Pinging…", foreground=WARNING)
        self._ping_btn.configure(state="disabled")
        self._on_ping(self._on_ping_result)

    def _on_ping_result(self, result=None, error=None):
        self._ping_btn.configure(state="normal")
        if error:
            self._ping_status.configure(text=f"Error: {error}", foreground=ERROR)
        else:
            elapsed_ms = (time.perf_counter() - self._ping_start) * 1000
            self._ping_status.configure(
                text=f"Pong!  {elapsed_ms:.1f} ms", foreground=SUCCESS
            )
            # Keep history of last 5
            existing = self._ping_hist.cget("text")
            lines = [l for l in existing.split("\n") if l.strip()][-4:]
            lines.append(f"→ {elapsed_ms:.1f} ms")
            self._ping_hist.configure(text="\n".join(lines))

    def _get_info(self):
        self._info_btn.configure(state="disabled")
        self._on_server_info(self._on_info_result)

    def _on_info_result(self, result=None, error=None):
        self._info_btn.configure(state="normal")
        if error:
            self._info_view.set_json({"error": str(error)})
        else:
            self._info_view.set_json(result)

    def set_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._ping_btn.configure(state=state)
        self._info_btn.configure(state=state)

    def set_server_info(self, info: dict):
        self._info_view.set_json(info)
