"""NewJobPanel — job-creation form.

Displays the selected operation details and lets the user browse for a local
input file, then sends a POST /api/jobs request.  On success, navigates
directly to :class:`~gui.panels.JobPanel.JobPanel`.

Logic calls (implement in logic/ApiClient.py)
----------------------------------------------
    logic.ApiClient.create_job(operation: str, filename: str) -> dict

    Returns:
        {"job_id": str, "status": "WAITING_FOR_UPLOAD"}

    Raises any exception on HTTP 4xx / network error.
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog

import logic.ApiClient as ApiClient          # TODO: implement logic/ApiClient.py
from gui import theme as T
from gui import widgets as W
from gui.components.BackButton import BackButton
from logic.logger import get_logger
from logic.WindowHandler import switch_panel

logger = get_logger("NewJobPanel")


class NewJobPanel(tk.Frame):
    """Form to create a new processing job."""

    def __init__(self, master, operation: dict):
        """
        Parameters
        ----------
        master:    Root Tk window.
        operation: Operation dict from :class:`~gui.panels.MainPanel.MainPanel`
                   with keys ``name``, ``extension``, ``description``.
        """
        super().__init__(master, bg=T.BG_DARK)
        self._op      = operation
        self._filepath: str = ""       # absolute path to the chosen file

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_header()
        self._build_form()
        self._build_footer()

    def _build_header(self):
        header = tk.Frame(self, bg=T.BG_DARK, pady=T.PAD)
        header.grid(row=0, column=0, sticky="ew", padx=T.PAD)

        back = BackButton(header, text="← Back")
        back.config(
            bg=T.BG_DARK, fg=T.TEXT_SEC,
            activebackground=T.BG_CARD, activeforeground=T.TEXT_PRI,
            relief="flat", font=T.FONT_BODY, cursor="hand2",
        )
        back.pack(anchor="w")

        W.styled_label(header, "Create New Job", style="title").pack(anchor="w", pady=(T.PAD_SM, 0))
        W.styled_label(header,
                       f'Operation: {self._op.get("name")}  •  '
                       f'Accepts: {self._op.get("extension")} files',
                       style="secondary").pack(anchor="w", pady=(4, 0))

    def _build_form(self):
        """Main form area."""
        body = tk.Frame(self, bg=T.BG_DARK)
        body.grid(row=1, column=0, sticky="nsew", padx=T.PAD * 2, pady=T.PAD)
        body.columnconfigure(1, weight=1)

        # ── Operation info card ──────────────────────────────────────
        info_card = W.card_frame(body)
        info_card.grid(row=0, column=0, columnspan=3, sticky="ew",
                       pady=(0, T.PAD), ipady=T.PAD_SM, ipadx=T.PAD)

        tk.Label(info_card, text="Operation Details",
                 bg=T.BG_CARD, fg=T.TEXT_SEC, font=T.FONT_SMALL).pack(anchor="w")

        detail_row = tk.Frame(info_card, bg=T.BG_CARD)
        detail_row.pack(fill="x", pady=(4, 0))

        def kv(parent, key, val, val_color=T.TEXT_PRI):
            r = tk.Frame(parent, bg=T.BG_CARD)
            r.pack(side="left", padx=(0, T.PAD * 2))
            tk.Label(r, text=key, bg=T.BG_CARD, fg=T.TEXT_SEC,
                     font=T.FONT_SMALL).pack(anchor="w")
            tk.Label(r, text=val, bg=T.BG_CARD, fg=val_color,
                     font=T.FONT_SUB).pack(anchor="w")

        kv(detail_row, "Name",      self._op.get("name", ""),        T.TEXT_PRI)
        kv(detail_row, "Extension", self._op.get("extension", ""),   T.INFO)
        kv(detail_row, "Description",
           self._op.get("description", ""), T.TEXT_SEC)

        # ── File chooser ─────────────────────────────────────────────
        tk.Label(body, text="Input File", bg=T.BG_DARK, fg=T.TEXT_SEC,
                 font=T.FONT_SMALL).grid(row=1, column=0, sticky="w",
                                         pady=(T.PAD_SM, 2))

        self._file_var = tk.StringVar(value="No file selected")
        file_entry = W.styled_entry(body, textvariable=self._file_var, width=50)
        file_entry.config(state="readonly", readonlybackground=T.BG_CARD,
                          fg=T.TEXT_SEC)
        file_entry.grid(row=2, column=0, columnspan=2, sticky="ew",
                        pady=(0, T.PAD_SM), ipady=4)
        self._file_entry = file_entry

        browse_btn = W.styled_button(
            body, "Browse…", command=self._browse_file, variant="secondary"
        )
        browse_btn.grid(row=2, column=2, padx=(T.PAD_SM, 0), pady=(0, T.PAD_SM))

        # File info line (size etc.)
        self._file_info_var = tk.StringVar()
        tk.Label(body, textvariable=self._file_info_var,
                 bg=T.BG_DARK, fg=T.TEXT_SEC,
                 font=T.FONT_SMALL, anchor="w").grid(row=3, column=0,
                                                      columnspan=3, sticky="ew")

        # ── Status / error message ───────────────────────────────────
        self._status_var = tk.StringVar()
        self._status_lbl = tk.Label(
            body,
            textvariable=self._status_var,
            bg=T.BG_DARK,
            fg=T.WARNING,
            font=T.FONT_BODY,
            wraplength=600,
            justify="left",
            anchor="w",
        )
        self._status_lbl.grid(row=4, column=0, columnspan=3,
                              sticky="ew", pady=(T.PAD, 0))

    def _build_footer(self):
        footer = tk.Frame(self, bg=T.BG_CARD, pady=T.PAD_SM)
        footer.grid(row=2, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)

        self._submit_btn = W.styled_button(
            footer,
            "Create Job  →",
            command=self._submit,
            variant="primary",
            width=18,
        )
        self._submit_btn.pack(side="right", padx=T.PAD)
        self._submit_btn.config(state="disabled")

        W.styled_label(footer,
                       "The file will be uploaded in the next step.",
                       style="secondary").pack(side="left", padx=T.PAD)

    # ------------------------------------------------------------------
    # Interactions
    # ------------------------------------------------------------------

    def _browse_file(self):
        ext = self._op.get("extension", "")
        # Build the file type filter
        type_name = f"{ext.lstrip('.')} files"
        filetypes = [(type_name, f"*{ext}"), ("All files", "*.*")]

        path = filedialog.askopenfilename(
            title="Select input file",
            filetypes=filetypes,
        )
        if not path:
            return  # user cancelled

        self._filepath = path
        basename = os.path.basename(path)
        size_bytes = os.path.getsize(path)

        self._file_var.set(path)
        self._file_info_var.set(
            f"File: {basename}  •  Size: {self._format_size(size_bytes)}"
        )

        # Validate extension (case-insensitive)
        _, chosen_ext = os.path.splitext(basename)
        if chosen_ext.lower() != ext.lower():
            self._set_status(
                f"⚠  File extension must be '{ext}'. "
                f"You selected '{chosen_ext}'.",
                T.DANGER,
            )
            self._submit_btn.config(state="disabled")
            return

        # Warn if over 10 MiB (server will reject it, but warn early)
        if size_bytes > 10 * 1024 * 1024:
            self._set_status(
                "⚠  File exceeds the 10 MiB limit and will be rejected by the server.",
                T.DANGER,
            )
            self._submit_btn.config(state="disabled")
            return

        self._set_status("", T.TEXT_SEC)
        self._submit_btn.config(state="normal")
        logger.info(f"User selected file: {basename} ({size_bytes} bytes)")

    def _submit(self):
        if not self._filepath:
            self._set_status("Please choose a file first.", T.WARNING)
            return

        basename = os.path.basename(self._filepath)
        operation = self._op.get("name", "")

        self._set_status("Creating job…", T.TEXT_SEC)
        self._submit_btn.config(state="disabled")

        def worker():
            try:
                # TODO: ApiClient.create_job(operation, filename) must return
                # {"job_id": str, "status": "WAITING_FOR_UPLOAD"}
                result = ApiClient.create_job(operation, basename)
                self.after(0, lambda: self._on_job_created(result))
            except Exception as exc:
                logger.error(f"Job creation failed: {exc}", exc_info=True)
                self.after(0, lambda: self._on_job_error(str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_job_created(self, result: dict):
        job_id = result.get("job_id", "")
        status = result.get("status", "")
        logger.info(f"Job created: {job_id} status={status}")
        self._set_status(f"✓  Job created: {job_id}", T.SUCCESS)

        # Navigate to the JobPanel, passing job info and the local file path
        from gui.panels.JobPanel import JobPanel
        switch_panel(
            self.winfo_toplevel(),
            JobPanel,
            job_id=job_id,
            operation=self._op,
            filename=os.path.basename(self._filepath),
            local_filepath=self._filepath,
        )

    def _on_job_error(self, msg: str):
        self._set_status(f"⚠  {msg}", T.DANGER)
        self._submit_btn.config(state="normal")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _set_status(self, msg: str, color: str = T.TEXT_SEC):
        self._status_var.set(msg)
        self._status_lbl.config(fg=color)

    @staticmethod
    def _format_size(n: int) -> str:
        if n >= 1024 * 1024:
            return f"{n / (1024 * 1024):.2f} MiB"
        if n >= 1024:
            return f"{n / 1024:.1f} KiB"
        return f"{n} B"
