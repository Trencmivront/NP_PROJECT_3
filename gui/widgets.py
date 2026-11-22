import tkinter as tk
from tkinter import ttk
from gui import theme as T


def styled_button(master, text, command=None, variant="primary", width=None, **kw):
    """Return a tk.Button pre-styled to match the dark theme.

    variant:
        "primary"  – blue filled button (default)
        "secondary"– slate filled button
        "danger"   – red filled button
        "ghost"    – transparent with accent text
    """
    palette = {
        "primary":   (T.BTN_BG,   T.TEXT_PRI, T.BTN_HOV),
        "secondary": (T.BG_CARD,  T.TEXT_PRI, T.BORDER),
        "danger":    (T.DANGER,   T.TEXT_PRI, "#b91c1c"),
        "ghost":     (T.BG_DARK,  T.ACCENT,   T.BG_CARD),
    }
    bg, fg, active_bg = palette.get(variant, palette["primary"])

    kw.setdefault("relief", "flat")
    kw.setdefault("cursor", "hand2")
    kw.setdefault("padx", T.PAD_SM)
    kw.setdefault("pady", 6)
    kw.setdefault("font", T.FONT_BODY)
    if width is not None:
        kw["width"] = width

    btn = tk.Button(
        master,
        text=text,
        bg=bg,
        fg=fg,
        activebackground=active_bg,
        activeforeground=T.TEXT_PRI,
        disabledforeground=T.TEXT_MUTED,
        command=command,
        **kw,
    )
    return btn


def styled_label(master, text, style="body", **kw):
    """Return a tk.Label pre-styled to match the dark theme.

    style: "title" | "head" | "sub" | "body" | "small" | "secondary" | "mono"
    """
    font_map = {
        "title":     T.FONT_TITLE,
        "head":      T.FONT_HEAD,
        "sub":       T.FONT_SUB,
        "body":      T.FONT_BODY,
        "small":     T.FONT_SMALL,
        "secondary": T.FONT_BODY,
        "mono":      T.FONT_MONO,
    }
    fg_map = {
        "title":     T.TEXT_PRI,
        "head":      T.TEXT_PRI,
        "sub":       T.TEXT_PRI,
        "body":      T.TEXT_PRI,
        "small":     T.TEXT_SEC,
        "secondary": T.TEXT_SEC,
        "mono":      T.INFO,
    }
    kw.setdefault("bg", T.BG_DARK)
    kw.setdefault("fg", fg_map.get(style, T.TEXT_PRI))
    kw.setdefault("font", font_map.get(style, T.FONT_BODY))
    return tk.Label(master, text=text, **kw)


def styled_entry(master, textvariable=None, width=40, placeholder="", **kw):
    """Return a tk.Entry pre-styled to match the dark theme."""
    kw.setdefault("font", T.FONT_BODY)
    kw.setdefault("relief", "flat")
    kw.setdefault("bd", 2)

    entry = tk.Entry(
        master,
        textvariable=textvariable,
        width=width,
        bg=T.BG_INPUT,
        fg=T.TEXT_PRI,
        insertbackground=T.TEXT_PRI,
        selectbackground=T.ACCENT,
        selectforeground=T.TEXT_PRI,
        disabledbackground=T.BG_CARD,
        disabledforeground=T.TEXT_MUTED,
        **kw,
    )
    return entry


def card_frame(master, **kw):
    """Return a tk.Frame styled as a dark card."""
    kw.setdefault("bg", T.BG_CARD)
    kw.setdefault("relief", "flat")
    kw.setdefault("bd", 0)
    return tk.Frame(master, **kw)


def separator(master, orient="horizontal"):
    """Return a thin ttk.Separator."""
    s = ttk.Separator(master, orient=orient)
    return s


def status_badge(master, status_text):
    """Return a Label styled as a coloured status badge."""
    color = T.STATUS_COLORS.get(status_text, T.TEXT_SEC)
    label = tk.Label(
        master,
        text=f"  {status_text}  ",
        bg=T.BG_DARK,
        fg=color,
        font=T.FONT_SUB,
        relief="flat",
    )
    return label
