"""MainPanel — the application home screen.

Displays the available processing operations fetched from the REST API and
lets the user open a new-job form for the selected operation.

Logic calls (implement in logic/ApiClient.py)
----------------------------------------------
    logic.ApiClient.get_operations() -> list[dict]

    Each dict must contain:
        "name"        : str   – name of the operation
        "extension"   : str   – accepted file extension  (e.g. ".txt")
        "description" : str   – human-readable description

The call is made in a background thread; the UI is updated via root.after().
"""

import threading
import tkinter as tk

from logic.ApiClient import ApiClient          # TODO: implement logic/ApiClient.py
from gui import theme as T
from gui import widgets as W
from logic.logger import get_logger
from logic.WindowHandler import switch_panel

logger = get_logger("MainPanel")


class MainPanel(tk.Frame):
    """Home screen: lists available operations and opens job creation."""

    def __init__(self, master):
        super().__init__(master, bg=T.BG_DARK)
        self._operations: list[dict] = []
        self._selected_op: dict | None = None

        self._build_ui()
        # Automatically fetch operations when the panel is shown
        self.after(100, self._fetch_operations)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_header()
        self._build_body()
        self._build_footer()

    def _build_header(self):
        header = tk.Frame(self, bg=T.BG_DARK, pady=T.PAD)
        header.grid(row=0, column=0, sticky="ew", padx=T.PAD)

        W.styled_label(header, "File Processing Service", style="title").pack(anchor="w")
        W.styled_label(header, "Select an operation below, then create a new job.",
                       style="secondary").pack(anchor="w", pady=(4, 0))

        # Status / error line beneath the subtitle
        self._status_var = tk.StringVar()
        self._status_lbl = tk.Label(
            header,
            textvariable=self._status_var,
            bg=T.BG_DARK,
            fg=T.WARNING,
            font=T.FONT_SMALL,
            anchor="w",
        )
        self._status_lbl.pack(anchor="w", pady=(2, 0))

    def _build_body(self):
        """Scrollable list of operation cards."""
        body = tk.Frame(self, bg=T.BG_DARK)
        body.grid(row=1, column=0, sticky="nsew", padx=T.PAD, pady=(0, T.PAD_SM))
        body.columnconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        # Section title + refresh button on the same row
        row_hd = tk.Frame(body, bg=T.BG_DARK)
        row_hd.grid(row=0, column=0, sticky="ew", pady=(0, T.PAD_SM))
        W.styled_label(row_hd, "Available Operations", style="head").pack(side="left")
        self._refresh_btn = W.styled_button(
            row_hd,
            "⟳  Refresh",
            command=self._fetch_operations,
            variant="ghost",
        )
        self._refresh_btn.pack(side="right")

        # Canvas + scrollbar for the card list
        canvas_frame = tk.Frame(body, bg=T.BG_DARK)
        canvas_frame.grid(row=1, column=0, sticky="nsew")
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)

        self._canvas = tk.Canvas(canvas_frame, bg=T.BG_DARK, highlightthickness=0)
        scrollbar = tk.Scrollbar(canvas_frame, orient="vertical",
                                 command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=scrollbar.set)

        self._canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Inner frame that holds the cards
        self._cards_frame = tk.Frame(self._canvas, bg=T.BG_DARK)
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._cards_frame, anchor="nw"
        )
        self._cards_frame.bind("<Configure>", self._on_frame_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)
        # Mouse-wheel scrolling
        self._canvas.bind("<MouseWheel>",   self._on_mousewheel)
        self._canvas.bind("<Button-4>",     self._on_mousewheel)
        self._canvas.bind("<Button-5>",     self._on_mousewheel)

        # Loading spinner label (shown while fetching)
        self._loading_lbl = tk.Label(
            self._cards_frame,
            text="Fetching operations…",
            bg=T.BG_DARK,
            fg=T.TEXT_SEC,
            font=T.FONT_BODY,
        )
        self._loading_lbl.pack(pady=T.PAD * 2)

    def _build_footer(self):
        footer = tk.Frame(self, bg=T.BG_CARD, pady=T.PAD_SM)
        footer.grid(row=2, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)

        self._create_btn = W.styled_button(
            footer,
            "Create New Job  →",
            command=self._open_new_job,
            variant="primary",
            width=20,
        )
        self._create_btn.pack(side="right", padx=T.PAD)
        self._create_btn.config(state="disabled")

        hint = W.styled_label(footer, "Select an operation above to continue.", style="secondary")
        hint.pack(side="left", padx=T.PAD)
        self._footer_hint = hint

    # ------------------------------------------------------------------
    # Operation fetching (background thread → main thread UI update)
    # ------------------------------------------------------------------

    def _fetch_operations(self):
        self._set_status("", T.TEXT_SEC)
        self._set_loading(True)
        self._refresh_btn.config(state="disabled")

        def worker():
            try:
                # TODO: ApiClient.get_operations() must return list[dict]
                # Each dict: {"name": str, "extension": str, "description": str}
                client = ApiClient()
                ops = client.get_operations()
                self.after(0, lambda: self._on_operations_loaded(ops))
            except Exception as e:
                logger.error(f"Failed to fetch operations: {e}", exc_info=True)
                self.after(0, lambda: self._on_fetch_error(str(e)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_operations_loaded(self, ops: list):
        self._operations = ops
        self._selected_op = None
        self._create_btn.config(state="disabled")
        self._footer_hint.config(text="Select an operation above to continue.")
        self._set_loading(False)
        self._refresh_btn.config(state="normal")
        self._render_cards()
        logger.info(f"Loaded {len(ops)} operation(s)")

    def _on_fetch_error(self, msg: str):
        self._set_loading(False)
        self._refresh_btn.config(state="normal")
        self._set_status(f"⚠  Could not reach the server: {msg}", T.DANGER)
        self._render_cards()   # render empty list with an error note

    # ------------------------------------------------------------------
    # Card rendering
    # ------------------------------------------------------------------

    def _render_cards(self):
        for widget in self._cards_frame.winfo_children():
            widget.destroy()

        if not self._operations:
            tk.Label(
                self._cards_frame,
                text="No operations available. Is the server running?",
                bg=T.BG_DARK,
                fg=T.TEXT_SEC,
                font=T.FONT_BODY,
            ).pack(pady=T.PAD * 2)
            return

        for op in self._operations:
            self._render_card(op)

    def _render_card(self, op: dict):
        card = W.card_frame(self._cards_frame)
        card.pack(fill="x", pady=(0, T.PAD_SM), padx=2, ipady=T.PAD_SM)
        card.columnconfigure(1, weight=1)

        # Coloured left accent bar
        bar = tk.Frame(card, bg=T.ACCENT, width=4)
        bar.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, T.PAD_SM))

        # Operation name + extension badge
        name_row = tk.Frame(card, bg=T.BG_CARD)
        name_row.grid(row=0, column=1, sticky="ew", padx=(0, T.PAD_SM), pady=(T.PAD_SM, 2))

        tk.Label(name_row, text=op.get("name", "?"),
                 bg=T.BG_CARD, fg=T.TEXT_PRI, font=T.FONT_SUB).pack(side="left")
        ext = op.get("extension", "")
        tk.Label(name_row, text=f" {ext}",
                 bg=T.BG_CARD, fg=T.INFO, font=T.FONT_SMALL).pack(side="left", padx=(4, 0))

        # Description
        desc = op.get("description", "")
        tk.Label(card, text=desc, bg=T.BG_CARD, fg=T.TEXT_SEC,
                 font=T.FONT_BODY, anchor="w", wraplength=600,
                 justify="left").grid(row=1, column=1, sticky="ew",
                                      padx=(0, T.PAD_SM), pady=(0, T.PAD_SM))

        # "Select" button on the right
        select_btn = W.styled_button(
            card,
            "Select",
            variant="secondary",
            width=10,
            command=lambda o=op, c=card: self._select_operation(o, c),
        )
        select_btn.grid(row=0, column=2, rowspan=2,
                        padx=T.PAD_SM, pady=T.PAD_SM, sticky="ns")

        # Store reference so we can highlight selected card
        card._op_data   = op
        card._select_btn = select_btn
        card._bar       = bar

    def _select_operation(self, op: dict, selected_card: tk.Frame):
        """Highlight the clicked card and enable the Create button."""
        self._selected_op = op

        # Reset all cards
        for widget in self._cards_frame.winfo_children():
            if isinstance(widget, tk.Frame) and hasattr(widget, "_op_data"):
                widget.configure(bg=T.BG_CARD)
                widget._bar.configure(bg=T.ACCENT)
                for child in widget.winfo_children():
                    if isinstance(child, (tk.Label, tk.Frame)):
                        try:
                            child.configure(bg=T.BG_CARD)
                        except Exception:
                            pass

        # Highlight selected
        selected_card.configure(bg=T.BG_DARK)
        selected_card._bar.configure(bg=T.SUCCESS)

        self._create_btn.config(state="normal")
        self._footer_hint.config(
            text=f'Operation "{op.get("name")}" selected  •  '
                 f'accepts {op.get("extension")} files'
        )
        logger.info(f"Selected operation: {op.get('name')}")

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def _open_new_job(self):
        if self._selected_op is None:
            self._set_status("Please select an operation first.", T.WARNING)
            return
        from gui.panels.NewJobPanel import NewJobPanel
        switch_panel(self.winfo_toplevel(), NewJobPanel,
                     operation=self._selected_op)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _set_loading(self, loading: bool):
        for widget in self._cards_frame.winfo_children():
            widget.destroy()
        if loading:
            self._loading_lbl = tk.Label(
                self._cards_frame,
                text="Fetching operations…",
                bg=T.BG_DARK,
                fg=T.TEXT_SEC,
                font=T.FONT_BODY,
            )
            self._loading_lbl.pack(pady=T.PAD * 2)

    def _set_status(self, msg: str, color: str = T.TEXT_SEC):
        self._status_var.set(msg)
        self._status_lbl.config(fg=color)

    def _on_frame_configure(self, _event=None):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        if event.num == 4:
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self._canvas.yview_scroll(1, "units")
        else:
            self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
