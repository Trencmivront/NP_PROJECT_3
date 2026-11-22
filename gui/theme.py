# Centralised theme constants for the entire GUI.
# Every panel imports from here so a colour change propagates everywhere.

BG_DARK    = "#0f172a"   # slate-900 — root window & panel background
BG_CARD    = "#1e293b"   # slate-800 — card / section background
BG_INPUT   = "#0f172a"   # text entry fill
BORDER     = "#334155"   # slate-700 — frame relief / separator colour

TEXT_PRI   = "#f1f5f9"   # slate-100 — primary labels
TEXT_SEC   = "#94a3b8"   # slate-400 — secondary / hint text
TEXT_MUTED = "#475569"   # slate-600 — placeholder / disabled text

ACCENT     = "#3b82f6"   # blue-500  — interactive highlights
BTN_BG     = "#2563eb"   # blue-600  — normal button
BTN_HOV    = "#1d4ed8"   # blue-700  — button hover
BTN_DIS    = "#334155"   # slate-700 — disabled button

SUCCESS    = "#22c55e"   # green-500
WARNING    = "#f59e0b"   # amber-500
DANGER     = "#ef4444"   # red-500
INFO       = "#38bdf8"   # sky-400

# Status → badge colour mapping
STATUS_COLORS = {
    "WAITING_FOR_UPLOAD": WARNING,
    "READY":              INFO,
    "PROCESSING":         ACCENT,
    "COMPLETED":          SUCCESS,
    "FAILED":             DANGER,
}

# Fonts  (family, size, weight)
FONT_TITLE  = ("Helvetica", 20, "bold")
FONT_HEAD   = ("Helvetica", 14, "bold")
FONT_SUB    = ("Helvetica", 11, "bold")
FONT_BODY   = ("Helvetica", 11)
FONT_SMALL  = ("Helvetica", 9)
FONT_MONO   = ("Courier",   10)

# Layout
PAD         = 16    # standard outer padding
PAD_SM      = 8     # small inner padding
RADIUS      = 6     # used in themed widgets where possible
