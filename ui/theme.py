"""Shared colour/font constants and ttk style configuration."""
import tkinter as tk
from tkinter import ttk

# Colour palette (dark theme)
BG        = "#1e1e2e"   # main background
BG2       = "#181825"   # slightly darker panels
BG3       = "#11111b"   # deepest background
FG        = "#cdd6f4"   # main text
FG2       = "#a6adc8"   # muted text
ACCENT    = "#89b4fa"   # blue accent
ACCENT2   = "#cba6f7"   # lavender
SUCCESS   = "#a6e3a1"   # green
ERROR     = "#f38ba8"   # red
WARNING   = "#fab387"   # peach
BORDER    = "#313244"   # borders
SEL_BG    = "#313244"   # selection background
ENTRY_BG  = "#1e1e2e"
BTN_BG    = "#313244"
BTN_HOV   = "#45475a"

FONT_FAMILY  = "Monospace"
FONT_NORM    = (FONT_FAMILY, 10)
FONT_SMALL   = (FONT_FAMILY, 9)
FONT_LARGE   = (FONT_FAMILY, 12, "bold")
FONT_MONO    = (FONT_FAMILY, 10)
FONT_LABEL   = (FONT_FAMILY, 9)


def apply_theme(root: tk.Tk):
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".",
        background=BG, foreground=FG,
        fieldbackground=ENTRY_BG,
        troughcolor=BG2,
        bordercolor=BORDER,
        darkcolor=BG2, lightcolor=BG3,
        relief="flat",
        font=FONT_NORM,
    )

    # Frames
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=BG2)
    style.configure("TLabelframe", background=BG2, bordercolor=BORDER)
    style.configure("TLabelframe.Label", background=BG2, foreground=ACCENT, font=FONT_SMALL)

    # Labels
    style.configure("TLabel", background=BG, foreground=FG)
    style.configure("Muted.TLabel", background=BG, foreground=FG2)
    style.configure("Panel.TLabel", background=BG2, foreground=FG)
    style.configure("Accent.TLabel", background=BG, foreground=ACCENT)
    style.configure("Success.TLabel", background=BG, foreground=SUCCESS)
    style.configure("Error.TLabel", background=BG, foreground=ERROR)
    style.configure("Heading.TLabel", background=BG, foreground=FG, font=FONT_LARGE)

    # Buttons
    style.configure("TButton",
        background=BTN_BG, foreground=FG,
        bordercolor=BORDER, focuscolor=ACCENT,
        padding=(8, 4), relief="flat",
    )
    style.map("TButton",
        background=[("active", BTN_HOV), ("pressed", ACCENT)],
        foreground=[("pressed", BG)],
    )
    style.configure("Accent.TButton",
        background=ACCENT, foreground=BG,
        padding=(10, 5),
    )
    style.map("Accent.TButton",
        background=[("active", ACCENT2), ("pressed", ACCENT2)],
    )
    style.configure("Danger.TButton",
        background=ERROR, foreground=BG,
        padding=(10, 5),
    )
    style.map("Danger.TButton",
        background=[("active", "#f5c6d0"), ("pressed", "#f5c6d0")],
    )

    # Entries
    style.configure("TEntry",
        fieldbackground=ENTRY_BG, foreground=FG,
        insertcolor=FG,
        bordercolor=BORDER,
        padding=(4, 3),
    )
    style.map("TEntry",
        bordercolor=[("focus", ACCENT)],
    )

    # Combobox
    style.configure("TCombobox",
        fieldbackground=ENTRY_BG, foreground=FG,
        background=BTN_BG,
        arrowcolor=FG2,
        bordercolor=BORDER,
    )
    style.map("TCombobox",
        fieldbackground=[("readonly", ENTRY_BG)],
        foreground=[("readonly", FG)],
        selectbackground=[("readonly", SEL_BG)],
    )

    # Notebook (tabs)
    style.configure("TNotebook", background=BG2, bordercolor=BORDER, tabmargins=0)
    style.configure("TNotebook.Tab",
        background=BG2, foreground=FG2,
        padding=(12, 6),
        bordercolor=BORDER,
    )
    style.map("TNotebook.Tab",
        background=[("selected", BG), ("active", BTN_HOV)],
        foreground=[("selected", ACCENT), ("active", FG)],
    )

    # Treeview
    style.configure("Treeview",
        background=BG2, foreground=FG,
        fieldbackground=BG2,
        bordercolor=BORDER,
        rowheight=24,
    )
    style.configure("Treeview.Heading",
        background=BG3, foreground=FG2,
        bordercolor=BORDER,
        relief="flat",
    )
    style.map("Treeview",
        background=[("selected", SEL_BG)],
        foreground=[("selected", ACCENT)],
    )

    # Scrollbar
    style.configure("TScrollbar",
        background=BG2, troughcolor=BG3,
        arrowcolor=FG2,
        bordercolor=BG2,
    )
    style.map("TScrollbar",
        background=[("active", BTN_HOV)],
    )

    # Separator
    style.configure("TSeparator", background=BORDER)

    # PanedWindow
    style.configure("TPanedwindow", background=BORDER)
    style.configure("Sash", sashthickness=5, sashpad=2)
