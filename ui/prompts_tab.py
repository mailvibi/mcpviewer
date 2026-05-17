"""Prompts tab — list prompts, fill arguments, retrieve messages."""
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

from .theme import FG, FG2, ACCENT, ERROR, SUCCESS, FONT_SMALL, FONT_NORM
from .widgets import JsonView, make_scrolled_listbox


class PromptsTab(ttk.Frame):

    def __init__(self, master, on_list: Callable, on_get: Callable, **kw):
        super().__init__(master, **kw)
        self._on_list = on_list
        self._on_get  = on_get
        self._prompts: list[dict] = []
        self._arg_vars: dict[str, tk.StringVar] = {}
        self._build()

    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(bar, text="Prompts", font=("Monospace", 11, "bold"),
                  foreground=ACCENT).pack(side="left")
        ttk.Button(bar, text="⟳ Refresh", command=self._on_list).pack(side="right")

        pane = ttk.PanedWindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # List
        left = ttk.Frame(pane, style="Panel.TFrame")
        pane.add(left, weight=1)
        ttk.Label(left, text="Prompts", foreground=FG2, font=FONT_SMALL).pack(
            anchor="w", padx=6, pady=(4, 2)
        )
        lf, self._listbox = make_scrolled_listbox(left)
        lf.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        self._listbox.bind("<<ListboxSelect>>", self._on_select)

        # Detail
        right = ttk.Frame(pane)
        pane.add(right, weight=3)

        self._name_lbl = ttk.Label(right, text="Select a prompt",
                                    font=("Monospace", 11, "bold"), foreground=ACCENT)
        self._name_lbl.pack(anchor="w", padx=8, pady=(6, 1))
        self._desc_lbl = ttk.Label(right, text="", foreground=FG2, font=FONT_SMALL,
                                    wraplength=450, justify="left")
        self._desc_lbl.pack(anchor="w", padx=8, pady=(0, 6))

        ttk.Separator(right).pack(fill="x", padx=8)

        self._args_outer = ttk.LabelFrame(right, text="Arguments", padding=6)
        self._args_outer.pack(fill="x", padx=8, pady=8)
        self._args_frame = ttk.Frame(self._args_outer)
        self._args_frame.pack(fill="both", expand=True)

        btn_row = ttk.Frame(right)
        btn_row.pack(fill="x", padx=8, pady=(0, 8))
        self._get_btn = ttk.Button(btn_row, text="▶  Get Prompt",
                                    style="Accent.TButton",
                                    command=self._get, state="disabled")
        self._get_btn.pack(side="left")
        self._status_lbl = ttk.Label(btn_row, text="", font=FONT_SMALL, foreground=FG2)
        self._status_lbl.pack(side="left", padx=8)

        ttk.Label(right, text="Messages", foreground=FG2, font=FONT_SMALL).pack(
            anchor="w", padx=8
        )
        self._result_view = JsonView(right)
        self._result_view.pack(fill="both", expand=True, padx=8, pady=(4, 8))

    def _on_select(self, _=None):
        sel = self._listbox.curselection()
        if not sel or sel[0] >= len(self._prompts):
            return
        p = self._prompts[sel[0]]
        self._name_lbl.configure(text=p.get("name", ""))
        self._desc_lbl.configure(text=p.get("description", ""))
        self._build_args(p.get("arguments", []))
        self._get_btn.configure(state="normal")
        self._result_view.set_text("")
        self._status_lbl.configure(text="")

    def _build_args(self, args: list[dict]):
        for w in self._args_frame.winfo_children():
            w.destroy()
        self._arg_vars.clear()

        if not args:
            ttk.Label(self._args_frame, text="(no arguments)",
                      foreground=FG2, font=FONT_SMALL).pack(anchor="w", padx=4)
            return

        for arg in args:
            name = arg.get("name", "")
            desc = arg.get("description", "")
            req  = arg.get("required", False)
            row = ttk.Frame(self._args_frame)
            row.pack(fill="x", pady=2)
            req_mark = " *" if req else ""
            ttk.Label(row, text=f"{name}{req_mark}", foreground=ACCENT,
                      font=FONT_SMALL, width=18, anchor="w").pack(side="left", padx=(0, 6))
            var = tk.StringVar()
            ttk.Entry(row, textvariable=var).pack(side="left", fill="x", expand=True)
            self._arg_vars[name] = var
            if desc:
                ttk.Label(self._args_frame, text=desc, foreground=FG2,
                          font=("Monospace", 8), wraplength=350).pack(
                    anchor="w", pady=(0, 2)
                )

    def _get(self):
        sel = self._listbox.curselection()
        if not sel or sel[0] >= len(self._prompts):
            return
        name = self._prompts[sel[0]]["name"]
        args = {k: v.get() for k, v in self._arg_vars.items() if v.get()}
        self._status_lbl.configure(text="Fetching…", foreground=FG2)
        self._get_btn.configure(state="disabled")
        self._on_get(name, args, self._on_result)

    def _on_result(self, result=None, error=None):
        self._get_btn.configure(state="normal")
        if error:
            self._status_lbl.configure(text="Error", foreground=ERROR)
            self._result_view.set_json({"error": str(error)})
        else:
            self._status_lbl.configure(text="OK", foreground=SUCCESS)
            self._result_view.set_json(result)

    def set_prompts(self, prompts: list[dict]):
        self._prompts = prompts
        self._listbox.delete(0, "end")
        for p in prompts:
            self._listbox.insert("end", p.get("name", "?"))

    def clear(self):
        self._prompts = []
        self._listbox.delete(0, "end")
        self._name_lbl.configure(text="Select a prompt")
        self._desc_lbl.configure(text="")
        for w in self._args_frame.winfo_children():
            w.destroy()
        self._result_view.set_text("")
        self._get_btn.configure(state="disabled")
