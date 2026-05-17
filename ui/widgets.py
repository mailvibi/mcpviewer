"""Reusable custom widgets."""
import json
import tkinter as tk
from tkinter import ttk
from typing import Any, Optional

from .theme import (
    BG, BG2, BG3, FG, FG2, ACCENT, ERROR, SUCCESS, WARNING,
    BORDER, ENTRY_BG, FONT_MONO, FONT_SMALL, FONT_NORM,
)


class ScrolledText(tk.Frame):
    """Text widget with vertical + horizontal scrollbars."""

    def __init__(self, master, readonly=False, mono=True, wrap="none", **kw):
        super().__init__(master, bg=BG2, bd=1, relief="flat",
                         highlightbackground=BORDER, highlightthickness=1)
        font = FONT_MONO if mono else FONT_NORM
        self.text = tk.Text(
            self, bg=BG2, fg=FG,
            insertbackground=FG,
            selectbackground=ACCENT, selectforeground=BG,
            font=font,
            wrap=wrap,
            relief="flat", bd=0,
            padx=6, pady=4,
            **kw,
        )
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.text.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        if readonly:
            self.text.configure(state="disabled")
            self._readonly = True
        else:
            self._readonly = False

    def set_text(self, content: str):
        was_disabled = self._readonly
        if was_disabled:
            self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        if was_disabled:
            self.text.configure(state="disabled")

    def append(self, content: str):
        was_disabled = self._readonly
        if was_disabled:
            self.text.configure(state="normal")
        self.text.insert("end", content)
        self.text.see("end")
        if was_disabled:
            self.text.configure(state="disabled")

    def get_text(self) -> str:
        return self.text.get("1.0", "end-1c")

    def clear(self):
        self.set_text("")


class JsonView(ScrolledText):
    """Read-only JSON viewer with syntax-ish coloring."""

    def __init__(self, master, **kw):
        super().__init__(master, readonly=True, mono=True, wrap="none", **kw)
        self.text.tag_configure("key",    foreground=ACCENT)
        self.text.tag_configure("string", foreground=SUCCESS)
        self.text.tag_configure("number", foreground=WARNING)
        self.text.tag_configure("bool",   foreground=ACCENT)
        self.text.tag_configure("null",   foreground=FG2)

    def set_json(self, data: Any):
        try:
            text = json.dumps(data, indent=2, default=str)
        except Exception:
            text = str(data)
        self.set_text(text)
        self._colorize()

    def _colorize(self):
        import re
        content = self.text.get("1.0", "end")
        self.text.configure(state="normal")
        patterns = [
            ("key",    r'"([^"]+)"\s*:'),
            ("string", r':\s*"([^"]*)"'),
            ("number", r':\s*(-?\d+\.?\d*)'),
            ("bool",   r':\s*(true|false)\b'),
            ("null",   r':\s*(null)\b'),
        ]
        for tag, pattern in patterns:
            for m in re.finditer(pattern, content):
                g = 1
                start_idx = f"1.0 + {m.start(g)} chars"
                end_idx = f"1.0 + {m.end(g)} chars"
                self.text.tag_add(tag, start_idx, end_idx)
        self.text.configure(state="disabled")


class LabeledEntry(ttk.Frame):
    """Label + Entry in a row."""

    def __init__(self, master, label: str, placeholder: str = "", password: bool = False, **kw):
        super().__init__(master, **kw)
        ttk.Label(self, text=label, style="Muted.TLabel", width=14, anchor="w").pack(
            side="left", padx=(0, 6)
        )
        self.var = tk.StringVar()
        show = "*" if password else ""
        self.entry = ttk.Entry(self, textvariable=self.var, show=show)
        self.entry.pack(side="left", fill="x", expand=True)
        if placeholder:
            self._add_placeholder(placeholder)

    def _add_placeholder(self, text: str):
        if not self.var.get():
            self.entry.insert(0, text)
            self.entry.configure(foreground=FG2)

        def on_focus_in(e):
            if self.entry.get() == text:
                self.entry.delete(0, "end")
                self.entry.configure(foreground=FG)

        def on_focus_out(e):
            if not self.entry.get():
                self.entry.insert(0, text)
                self.entry.configure(foreground=FG2)

        self.entry.bind("<FocusIn>", on_focus_in)
        self.entry.bind("<FocusOut>", on_focus_out)

    def get(self) -> str:
        return self.var.get()

    def set(self, value: str):
        self.var.set(value)


class StatusBar(ttk.Frame):
    """Bottom status bar."""

    def __init__(self, master, **kw):
        super().__init__(master, style="Panel.TFrame", **kw)
        self._dot = ttk.Label(self, text="●", style="Panel.TLabel")
        self._dot.pack(side="left", padx=(8, 4))
        self._label = ttk.Label(self, text="Disconnected", style="Panel.TLabel")
        self._label.pack(side="left", padx=(0, 12))
        self._info = ttk.Label(self, text="", style="Muted.TLabel")
        self._info.pack(side="left")

    def set_disconnected(self, msg: str = "Disconnected"):
        self._dot.configure(foreground=FG2)
        self._label.configure(text=msg, foreground=FG2)

    def set_connecting(self):
        self._dot.configure(foreground=WARNING)
        self._label.configure(text="Connecting…", foreground=WARNING)

    def set_connected(self, server_name: str = ""):
        self._dot.configure(foreground=SUCCESS)
        self._label.configure(
            text=f"Connected  {server_name}".strip(), foreground=SUCCESS
        )

    def set_error(self, msg: str):
        self._dot.configure(foreground=ERROR)
        self._label.configure(text=msg, foreground=ERROR)

    def set_info(self, text: str):
        self._info.configure(text=text)


class CollapsibleFrame(ttk.Frame):
    """Frame that can be collapsed/expanded."""

    def __init__(self, master, title: str, expanded: bool = True, **kw):
        super().__init__(master, **kw)
        self._expanded = expanded

        hdr = ttk.Frame(self)
        hdr.pack(fill="x")
        self._toggle_btn = ttk.Label(
            hdr,
            text=("▼ " if expanded else "► ") + title,
            foreground=ACCENT, cursor="hand2",
            font=FONT_SMALL,
        )
        self._toggle_btn.pack(side="left", padx=4, pady=2)
        self._toggle_btn.bind("<Button-1>", self._toggle)

        self.body = ttk.Frame(self)
        if expanded:
            self.body.pack(fill="both", expand=True)

    def _toggle(self, _=None):
        self._expanded = not self._expanded
        text = self._toggle_btn.cget("text")
        title = text[2:]   # strip "▼ " / "► "
        if self._expanded:
            self._toggle_btn.configure(text="▼ " + title)
            self.body.pack(fill="both", expand=True)
        else:
            self._toggle_btn.configure(text="► " + title)
            self.body.pack_forget()


class KeyValueEditor(ttk.Frame):
    """Editable key=value list (for env vars / headers)."""

    def __init__(self, master, **kw):
        super().__init__(master, **kw)
        self._rows: list[tuple[tk.StringVar, tk.StringVar]] = []

        self._list_frame = ttk.Frame(self)
        self._list_frame.pack(fill="both", expand=True)

        add_btn = ttk.Button(self, text="+ Add", command=self._add_row, style="TButton")
        add_btn.pack(anchor="w", pady=(4, 0))

    def _add_row(self, key: str = "", val: str = ""):
        row_frame = ttk.Frame(self._list_frame)
        row_frame.pack(fill="x", pady=1)

        kv = tk.StringVar(value=key)
        vv = tk.StringVar(value=val)
        self._rows.append((kv, vv))

        k_entry = ttk.Entry(row_frame, textvariable=kv, width=18)
        k_entry.pack(side="left", padx=(0, 3))
        v_entry = ttk.Entry(row_frame, textvariable=vv)
        v_entry.pack(side="left", fill="x", expand=True, padx=(0, 3))

        def remove():
            self._rows.remove((kv, vv))
            row_frame.destroy()

        ttk.Button(row_frame, text="✕", command=remove, width=3).pack(side="left")

    def get_dict(self) -> dict:
        return {k.get(): v.get() for k, v in self._rows if k.get()}

    def set_dict(self, d: dict):
        # Clear existing
        for w in self._list_frame.winfo_children():
            w.destroy()
        self._rows.clear()
        for k, v in d.items():
            self._add_row(k, v)


def make_scrolled_listbox(master, **kw) -> tuple[tk.Frame, tk.Listbox]:
    frame = tk.Frame(master, bg=BG2, bd=1, relief="flat",
                     highlightbackground=BORDER, highlightthickness=1)
    vsb = ttk.Scrollbar(frame, orient="vertical")
    lb = tk.Listbox(
        frame,
        bg=BG2, fg=FG,
        selectbackground=ACCENT, selectforeground=BG,
        activestyle="none",
        relief="flat", bd=0,
        yscrollcommand=vsb.set,
        font=FONT_NORM,
        **kw,
    )
    vsb.configure(command=lb.yview)
    lb.pack(side="left", fill="both", expand=True)
    vsb.pack(side="right", fill="y")
    return frame, lb
