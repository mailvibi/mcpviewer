"""Console tab — request/response history and server notifications."""
import datetime
import json
import tkinter as tk
from tkinter import ttk
from typing import Any

from .theme import BG, BG2, FG, FG2, ACCENT, ERROR, SUCCESS, WARNING, BORDER, FONT_MONO, FONT_SMALL
from .widgets import JsonView, ScrolledText


class ConsoleTab(ttk.Frame):

    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self._entries: list[dict] = []
        self._selected: int = -1
        self._build()

    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(bar, text="Console", font=("Monospace", 11, "bold"),
                  foreground=ACCENT).pack(side="left")
        ttk.Button(bar, text="Clear", command=self.clear).pack(side="right")

        pane = ttk.PanedWindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Left — log list
        left = ttk.Frame(pane, style="Panel.TFrame")
        pane.add(left, weight=1)
        ttk.Label(left, text="Log", foreground=FG2, font=FONT_SMALL).pack(
            anchor="w", padx=6, pady=(4, 2)
        )

        self._tree = ttk.Treeview(
            left,
            columns=("time", "type", "summary"),
            show="headings",
            selectmode="browse",
        )
        self._tree.heading("time",    text="Time")
        self._tree.heading("type",    text="Type")
        self._tree.heading("summary", text="Summary")
        self._tree.column("time",    width=70,  stretch=False)
        self._tree.column("type",    width=90,  stretch=False)
        self._tree.column("summary", width=200, stretch=True)

        vsb = ttk.Scrollbar(left, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=(0, 4))
        vsb.pack(side="left", fill="y", padx=(0, 4), pady=(0, 4))

        self._tree.tag_configure("request",      foreground=ACCENT)
        self._tree.tag_configure("response",     foreground=SUCCESS)
        self._tree.tag_configure("notification", foreground=WARNING)
        self._tree.tag_configure("error",        foreground=ERROR)

        self._tree.bind("<<TreeviewSelect>>", self._on_select)

        # Right — detail view
        right = ttk.Frame(pane)
        pane.add(right, weight=2)
        ttk.Label(right, text="Detail", foreground=FG2, font=FONT_SMALL).pack(
            anchor="w", padx=8, pady=(4, 2)
        )
        self._detail_view = JsonView(right)
        self._detail_view.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _on_select(self, _=None):
        sel = self._tree.selection()
        if not sel:
            return
        iid = sel[0]
        try:
            idx = int(iid)
            if 0 <= idx < len(self._entries):
                self._detail_view.set_json(self._entries[idx])
        except (ValueError, IndexError):
            pass

    def _add(self, kind: str, summary: str, data: Any):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        idx = len(self._entries)
        self._entries.append({"kind": kind, "time": ts, "summary": summary, "data": data})
        self._tree.insert("", "end", iid=str(idx),
                          values=(ts, kind, summary[:60]), tags=(kind,))
        # Auto-scroll
        children = self._tree.get_children()
        if children:
            self._tree.see(children[-1])

    def log_request(self, method: str, params: Any = None):
        self._add("request", method, {"method": method, "params": params})

    def log_response(self, method: str, result: Any = None, error: Any = None):
        if error:
            self._add("error", f"{method} → error", {"method": method, "error": error})
        else:
            self._add("response", f"{method} → ok", {"method": method, "result": result})

    def log_notification(self, method: str, params: Any = None):
        self._add("notification", method, {"method": method, "params": params})

    def log_event(self, kind: str, summary: str, data: Any = None):
        self._add(kind, summary, data)

    def clear(self):
        self._entries.clear()
        for iid in self._tree.get_children():
            self._tree.delete(iid)
        self._detail_view.set_text("")
