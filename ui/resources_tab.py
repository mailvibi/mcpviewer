"""Resources tab — list and read MCP resources."""
import json
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

from .theme import FG, FG2, ACCENT, ERROR, SUCCESS, BORDER, FONT_SMALL
from .widgets import JsonView, make_scrolled_listbox


class ResourcesTab(ttk.Frame):

    def __init__(self, master, on_list: Callable, on_read: Callable, **kw):
        super().__init__(master, **kw)
        self._on_list = on_list
        self._on_read = on_read
        self._resources: list[dict] = []
        self._build()

    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(bar, text="Resources", font=("Monospace", 11, "bold"),
                  foreground=ACCENT).pack(side="left")
        ttk.Button(bar, text="⟳ Refresh", command=self._on_list).pack(side="right")

        pane = ttk.PanedWindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # List
        left = ttk.Frame(pane, style="Panel.TFrame")
        pane.add(left, weight=1)
        ttk.Label(left, text="Resources", foreground=FG2, font=FONT_SMALL).pack(
            anchor="w", padx=6, pady=(4, 2)
        )
        lf, self._listbox = make_scrolled_listbox(left)
        lf.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        self._listbox.bind("<<ListboxSelect>>", self._on_select)

        # Detail
        right = ttk.Frame(pane)
        pane.add(right, weight=3)

        self._name_lbl = ttk.Label(right, text="Select a resource",
                                    font=("Monospace", 11, "bold"), foreground=ACCENT)
        self._name_lbl.pack(anchor="w", padx=8, pady=(6, 1))
        self._uri_lbl = ttk.Label(right, text="", foreground=FG2, font=FONT_SMALL)
        self._uri_lbl.pack(anchor="w", padx=8, pady=(0, 4))

        meta_frame = ttk.Frame(right)
        meta_frame.pack(fill="x", padx=8, pady=(0, 4))
        self._mime_lbl = ttk.Label(meta_frame, text="", foreground=FG2, font=FONT_SMALL)
        self._mime_lbl.pack(side="left")

        btn_row = ttk.Frame(right)
        btn_row.pack(fill="x", padx=8, pady=(0, 8))
        self._read_btn = ttk.Button(btn_row, text="▶  Read Resource",
                                     style="Accent.TButton",
                                     command=self._read, state="disabled")
        self._read_btn.pack(side="left")
        self._status_lbl = ttk.Label(btn_row, text="", foreground=FG2, font=FONT_SMALL)
        self._status_lbl.pack(side="left", padx=8)

        ttk.Label(right, text="Content", foreground=FG2, font=FONT_SMALL).pack(
            anchor="w", padx=8
        )
        self._content_view = JsonView(right)
        self._content_view.pack(fill="both", expand=True, padx=8, pady=(4, 8))

    def _on_select(self, _=None):
        sel = self._listbox.curselection()
        if not sel or sel[0] >= len(self._resources):
            return
        r = self._resources[sel[0]]
        self._name_lbl.configure(text=r.get("name", ""))
        self._uri_lbl.configure(text=r.get("uri", ""))
        self._mime_lbl.configure(text=r.get("mimeType", ""))
        self._read_btn.configure(state="normal")
        self._content_view.set_text("")
        self._status_lbl.configure(text="")

    def _read(self):
        sel = self._listbox.curselection()
        if not sel or sel[0] >= len(self._resources):
            return
        uri = self._resources[sel[0]].get("uri", "")
        self._status_lbl.configure(text="Reading…", foreground=FG2)
        self._read_btn.configure(state="disabled")
        self._on_read(uri, self._on_result)

    def _on_result(self, result=None, error=None):
        self._read_btn.configure(state="normal")
        if error:
            self._status_lbl.configure(text=f"Error", foreground=ERROR)
            self._content_view.set_json({"error": str(error)})
        else:
            self._status_lbl.configure(text="OK", foreground=SUCCESS)
            # Flatten content list for display
            contents = result.get("contents", []) if isinstance(result, dict) else []
            if len(contents) == 1:
                c = contents[0]
                text = c.get("text") or c.get("blob") or c
                if isinstance(text, str):
                    try:
                        self._content_view.set_json(json.loads(text))
                    except Exception:
                        self._content_view.set_text(text)
                else:
                    self._content_view.set_json(text)
            else:
                self._content_view.set_json(result)

    def set_resources(self, resources: list[dict]):
        self._resources = resources
        self._listbox.delete(0, "end")
        for r in resources:
            label = r.get("name") or r.get("uri", "?")
            self._listbox.insert("end", label)

    def clear(self):
        self._resources = []
        self._listbox.delete(0, "end")
        self._name_lbl.configure(text="Select a resource")
        self._uri_lbl.configure(text="")
        self._content_view.set_text("")
        self._read_btn.configure(state="disabled")
