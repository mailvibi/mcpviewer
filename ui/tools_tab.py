"""Tools tab — list tools, build argument forms, execute and show results."""
import json
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Optional

from .theme import BG, BG2, BG3, FG, FG2, ACCENT, ERROR, SUCCESS, BORDER, FONT_SMALL, FONT_NORM
from .widgets import JsonView, ScrolledText, make_scrolled_listbox


class DynamicForm(ttk.Frame):
    """Builds an input form from a JSON Schema properties dict."""

    def __init__(self, master, schema: dict, **kw):
        super().__init__(master, **kw)
        self._fields: dict[str, Any] = {}   # name → widget/var
        self._required: set[str] = set(schema.get("required", []))
        props = schema.get("properties", {})
        if not props:
            ttk.Label(self, text="(no parameters)", foreground=FG2).pack(anchor="w", padx=4)
            return
        for name, prop in props.items():
            self._add_field(name, prop)

    def _add_field(self, name: str, prop: dict):
        row = ttk.Frame(self)
        row.pack(fill="x", pady=3)

        req_mark = " *" if name in self._required else ""
        lbl_text = f"{name}{req_mark}"
        desc = prop.get("description", "")
        typ  = prop.get("type", "string")

        ttk.Label(row, text=lbl_text, foreground=ACCENT,
                  font=FONT_SMALL, width=20, anchor="w").pack(side="left", padx=(0, 6))

        if typ == "boolean":
            var = tk.BooleanVar(value=prop.get("default", False))
            cb = ttk.Checkbutton(row, variable=var)
            cb.pack(side="left")
            self._fields[name] = ("bool", var)
        elif typ in ("integer", "number"):
            var = tk.StringVar(value=str(prop.get("default", "")))
            e = ttk.Entry(row, textvariable=var, width=20)
            e.pack(side="left", fill="x", expand=True)
            self._fields[name] = ("number", var)
        elif typ == "array" or typ == "object":
            var = tk.StringVar(value=json.dumps(prop.get("default", [] if typ == "array" else {})))
            e = ttk.Entry(row, textvariable=var)
            e.pack(side="left", fill="x", expand=True)
            self._fields[name] = ("json", var)
        else:
            # multi-line if description hints at it
            var = tk.StringVar(value=str(prop.get("default", "")))
            e = ttk.Entry(row, textvariable=var)
            e.pack(side="left", fill="x", expand=True)
            self._fields[name] = ("string", var)

        if desc:
            ttk.Label(self, text=desc, foreground=FG2, font=("Monospace", 8),
                      wraplength=300, justify="left").pack(anchor="w", padx=(0, 0), pady=(0, 2))

    def get_values(self) -> dict:
        result = {}
        for name, (typ, var) in self._fields.items():
            raw = var.get()
            if typ == "bool":
                result[name] = bool(raw)
            elif typ == "number":
                if raw.strip():
                    try:
                        result[name] = int(raw) if "." not in raw else float(raw)
                    except ValueError:
                        result[name] = raw
            elif typ == "json":
                if raw.strip():
                    try:
                        result[name] = json.loads(raw)
                    except Exception:
                        result[name] = raw
            else:
                if raw:
                    result[name] = raw
        return result


class ToolsTab(ttk.Frame):
    """Tools tab with list on left, form + results on right."""

    def __init__(self, master, on_list_tools: Callable, on_call_tool: Callable, **kw):
        super().__init__(master, **kw)
        self._on_list_tools = on_list_tools
        self._on_call_tool  = on_call_tool
        self._tools: list[dict] = []
        self._selected_tool: Optional[dict] = None
        self._form: Optional[DynamicForm] = None
        self._build()

    def _build(self):
        # Top toolbar
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(bar, text="Tools", font=("Monospace", 11, "bold"),
                  foreground=ACCENT).pack(side="left")
        ttk.Button(bar, text="⟳ Refresh", command=self._refresh).pack(side="right")

        # Horizontal pane: list | detail
        pane = ttk.PanedWindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # --- Left: tool list ---
        left = ttk.Frame(pane, style="Panel.TFrame")
        pane.add(left, weight=1)
        ttk.Label(left, text="Available Tools", foreground=FG2,
                  font=FONT_SMALL).pack(anchor="w", padx=6, pady=(4, 2))
        lf, self._listbox = make_scrolled_listbox(left)
        lf.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        self._listbox.bind("<<ListboxSelect>>", self._on_select)

        # --- Right: detail pane ---
        right = ttk.Frame(pane)
        pane.add(right, weight=3)

        # Tool name + description
        self._name_lbl = ttk.Label(right, text="Select a tool", font=("Monospace", 11, "bold"),
                                    foreground=ACCENT)
        self._name_lbl.pack(anchor="w", padx=8, pady=(6, 2))
        self._desc_lbl = ttk.Label(right, text="", foreground=FG2,
                                    font=FONT_SMALL, wraplength=500, justify="left")
        self._desc_lbl.pack(anchor="w", padx=8, pady=(0, 6))

        ttk.Separator(right).pack(fill="x", padx=8)

        # Parameters form in scrollable frame
        form_outer = ttk.LabelFrame(right, text="Parameters", padding=6)
        form_outer.pack(fill="x", padx=8, pady=8)
        self._form_container = ttk.Frame(form_outer)
        self._form_container.pack(fill="both", expand=True)

        # Execute button
        self._exec_btn = ttk.Button(right, text="▶  Run Tool", style="Accent.TButton",
                                     command=self._execute, state="disabled")
        self._exec_btn.pack(padx=8, pady=(0, 8), anchor="w")

        # Results
        res_lbl_frame = ttk.Frame(right)
        res_lbl_frame.pack(fill="x", padx=8)
        ttk.Label(res_lbl_frame, text="Result", foreground=FG2, font=FONT_SMALL).pack(side="left")
        self._result_status = ttk.Label(res_lbl_frame, text="", foreground=FG2, font=FONT_SMALL)
        self._result_status.pack(side="left", padx=6)

        self._result_view = JsonView(right)
        self._result_view.pack(fill="both", expand=True, padx=8, pady=(4, 8))

    def _refresh(self):
        self._on_list_tools()

    def _on_select(self, _=None):
        sel = self._listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx < len(self._tools):
            self._load_tool(self._tools[idx])

    def _load_tool(self, tool: dict):
        self._selected_tool = tool
        self._name_lbl.configure(text=tool.get("name", ""))
        self._desc_lbl.configure(text=tool.get("description", ""))

        # Rebuild form
        for w in self._form_container.winfo_children():
            w.destroy()

        schema = tool.get("inputSchema", {})
        self._form = DynamicForm(self._form_container, schema)
        self._form.pack(fill="both", expand=True)

        self._exec_btn.configure(state="normal")
        self._result_view.set_text("")
        self._result_status.configure(text="")

    def _execute(self):
        if not self._selected_tool:
            return
        args = self._form.get_values() if self._form else {}
        self._result_status.configure(text="Running…", foreground=FG2)
        self._exec_btn.configure(state="disabled")
        self._on_call_tool(self._selected_tool["name"], args, self._on_result)

    def _on_result(self, result=None, error=None):
        self._exec_btn.configure(state="normal")
        if error:
            self._result_status.configure(text=f"Error: {error}", foreground=ERROR)
            self._result_view.set_json({"error": str(error)})
        else:
            is_error = result.get("isError", False) if isinstance(result, dict) else False
            color = ERROR if is_error else SUCCESS
            self._result_status.configure(
                text="Error result" if is_error else "Success", foreground=color
            )
            self._result_view.set_json(result)

    def set_tools(self, tools: list[dict]):
        self._tools = tools
        self._listbox.delete(0, "end")
        for t in tools:
            self._listbox.insert("end", t.get("name", "?"))

    def clear(self):
        self._tools = []
        self._listbox.delete(0, "end")
        self._name_lbl.configure(text="Select a tool")
        self._desc_lbl.configure(text="")
        self._result_view.set_text("")
        for w in self._form_container.winfo_children():
            w.destroy()
        self._exec_btn.configure(state="disabled")
