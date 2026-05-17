"""Left sidebar: connection configuration panel."""
import shlex
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

from .theme import BG, BG2, BG3, FG, FG2, ACCENT, BORDER, FONT_SMALL, FONT_NORM
from .widgets import CollapsibleFrame, KeyValueEditor, LabeledEntry


class Sidebar(ttk.Frame):
    """Connection configuration sidebar."""

    def __init__(self, master, on_connect: Callable, on_disconnect: Callable, **kw):
        super().__init__(master, style="Panel.TFrame", **kw)
        self._on_connect = on_connect
        self._on_disconnect = on_disconnect
        self._connected = False
        self._build()

    def _build(self):
        # Header
        hdr = ttk.Frame(self, style="Panel.TFrame")
        hdr.pack(fill="x", padx=10, pady=(12, 8))
        ttk.Label(hdr, text="MCP Inspector", style="Panel.TLabel",
                  font=("Monospace", 13, "bold"), foreground=ACCENT).pack(anchor="w")
        ttk.Label(hdr, text="Model Context Protocol", style="Muted.TLabel",
                  font=("Monospace", 8)).pack(anchor="w")

        ttk.Separator(self).pack(fill="x", pady=4)

        # Scrollable content
        canvas = tk.Canvas(self, bg=BG2, bd=0, highlightthickness=0)
        vsb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = ttk.Frame(canvas, style="Panel.TFrame")
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _on_canvas_resize(e):
            canvas.itemconfig(win_id, width=e.width)

        inner.bind("<Configure>", _on_configure)
        canvas.bind("<Configure>", _on_canvas_resize)

        # Mouse wheel scroll
        def _scroll(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _scroll)

        self._build_transport_section(inner)
        self._build_connect_button(inner)

    def _build_transport_section(self, parent):
        pad = {"padx": 10, "pady": 4, "fill": "x"}

        # Transport selector
        ttk.Label(parent, text="Transport", style="Muted.TLabel",
                  font=("Monospace", 8)).pack(anchor="w", padx=10, pady=(8, 2))
        self._transport_var = tk.StringVar(value="stdio")
        transport_frame = ttk.Frame(parent, style="Panel.TFrame")
        transport_frame.pack(fill="x", padx=10, pady=(0, 8))
        for val, label in [("stdio", "STDIO"), ("sse", "SSE"), ("http", "HTTP")]:
            rb = ttk.Radiobutton(
                transport_frame, text=label,
                variable=self._transport_var, value=val,
                command=self._on_transport_change,
            )
            rb.pack(side="left", padx=(0, 8))

        # --- STDIO section ---
        self._stdio_frame = CollapsibleFrame(parent, "STDIO Configuration",
                                              style="Panel.TFrame")
        self._stdio_frame.pack(**pad)
        bf = self._stdio_frame.body

        ttk.Label(bf, text="Command", style="Muted.TLabel", font=("Monospace", 8)).pack(
            anchor="w", padx=4, pady=(4, 1)
        )
        self._cmd_var = tk.StringVar()
        ttk.Entry(bf, textvariable=self._cmd_var).pack(
            fill="x", padx=4, pady=(0, 4)
        )

        ttk.Label(bf, text="Arguments (space-separated)", style="Muted.TLabel",
                  font=("Monospace", 8)).pack(anchor="w", padx=4, pady=(0, 1))
        self._args_var = tk.StringVar()
        ttk.Entry(bf, textvariable=self._args_var).pack(
            fill="x", padx=4, pady=(0, 4)
        )

        ttk.Label(bf, text="Environment Variables", style="Muted.TLabel",
                  font=("Monospace", 8)).pack(anchor="w", padx=4, pady=(0, 2))
        self._env_editor = KeyValueEditor(bf, style="Panel.TFrame")
        self._env_editor.pack(fill="x", padx=4, pady=(0, 6))

        # --- HTTP / SSE section ---
        self._url_frame = CollapsibleFrame(parent, "URL Configuration",
                                            style="Panel.TFrame")
        self._url_frame.pack(**pad)
        uf = self._url_frame.body

        ttk.Label(uf, text="URL  (e.g. 127.0.0.1:8081 or http://host/sse)",
                  style="Muted.TLabel", font=("Monospace", 8)).pack(
            anchor="w", padx=4, pady=(4, 1)
        )
        self._url_var = tk.StringVar()
        ttk.Entry(uf, textvariable=self._url_var).pack(
            fill="x", padx=4, pady=(0, 4)
        )

        ttk.Label(uf, text="Headers", style="Muted.TLabel",
                  font=("Monospace", 8)).pack(anchor="w", padx=4, pady=(0, 2))
        self._headers_editor = KeyValueEditor(uf, style="Panel.TFrame")
        self._headers_editor.pack(fill="x", padx=4, pady=(0, 6))

        # Initially hide URL frame
        self._url_frame.pack_forget()

    def _build_connect_button(self, parent):
        self._conn_btn = ttk.Button(
            parent, text="Connect", style="Accent.TButton",
            command=self._toggle_connection,
        )
        self._conn_btn.pack(fill="x", padx=10, pady=10)

    def _on_transport_change(self):
        t = self._transport_var.get()
        if t == "stdio":
            self._stdio_frame.pack(padx=10, pady=4, fill="x")
            self._url_frame.pack_forget()
        else:
            self._stdio_frame.pack_forget()
            self._url_frame.pack(padx=10, pady=4, fill="x")

    def _toggle_connection(self):
        if self._connected:
            self._on_disconnect()
        else:
            self._on_connect(self._get_config())

    def _get_config(self) -> dict:
        t = self._transport_var.get()
        if t == "stdio":
            raw_args = self._args_var.get().strip()
            try:
                args = shlex.split(raw_args) if raw_args else []
            except ValueError:
                args = raw_args.split()
            return {
                "transport": t,
                "command": self._cmd_var.get().strip(),
                "args": args,
                "env": self._env_editor.get_dict(),
            }
        else:
            return {
                "transport": t,
                "url": self._url_var.get().strip(),
                "headers": self._headers_editor.get_dict(),
            }

    def set_connected(self, connected: bool):
        self._connected = connected
        if connected:
            self._conn_btn.configure(text="Disconnect", style="Danger.TButton")
        else:
            self._conn_btn.configure(text="Connect", style="Accent.TButton")

    def set_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self._conn_btn.configure(state=state)
