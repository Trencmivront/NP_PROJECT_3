"""JobPanel — job lifecycle screen.

Covers all stages of one job:
  WAITING_FOR_UPLOAD → (upload) → READY → (run) → PROCESSING → COMPLETED / FAILED

Logic calls (implement in logic/)
----------------------------------
    logic.TransferClient.upload_file(job_id, local_filepath, filename) -> dict
        Returns {"ok": True, "status": "READY"} on success.
        Raises on failure. -> DONE

    logic.ApiClient.run_job(job_id) -> dict
        Returns {"job_id": str, "status": "PROCESSING"}.

    logic.ApiClient.get_job_status(job_id) -> dict
        Returns {"job_id", "operation", "filename", "status", "error"}.

    logic.ApiClient.get_job_result(job_id) -> dict
        Returns {"job_id", "status", "result": dict, "report_filename": str}.

    logic.TransferClient.download_report(job_id, report_filename, save_path) -> dict
        Returns {"ok": True, "saved_to": str}.
        Raises on failure.
"""

import json
import threading
import tkinter as tk
from tkinter import filedialog
from logic.customenums import *

from logic.ApiClient import ApiClient
from logic.FileTransferClient import TransferClient
from logic.customenums import JobStatusEnums
from gui import theme as T
from gui import widgets as W
from gui.components.BackButton import BackButton
from logic.logger import get_logger

logger = get_logger("JobPanel")

# How often (ms) to poll for status while PROCESSING
_POLL_INTERVAL = 2000

class JobPanel(tk.Frame):
    """Full lifecycle view for a single job."""

    def __init__(self, master, job_id: str, operation: dict, local_filepath: str):
        """
        Parameters
        ----------
        master          : Root Tk window.
        job_id          : UUID returned by POST /api/jobs.
        operation       : Operation dict (name, extension, description).
        filename        : Basename of the file (registered with the server).
        local_filepath  : Absolute local path to the input file.
        """
        super().__init__(master, bg=T.BG_DARK)
        self._job_id        = job_id
        self._op            = operation
        self._local_path    = local_filepath
        self._status        = JobStatusEnums.WAITING_FOR_UPLOAD
        self._report_fname  = ""
        self._polling       = False

        # initialize the client globally
        self.api_client = ApiClient()

        self._build_ui()
        self._refresh_ui_for_status()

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

        back = BackButton(header, text="← Back")
        back.config(
            bg=T.BG_DARK, fg=T.TEXT_SEC,
            activebackground=T.BG_CARD, activeforeground=T.TEXT_PRI,
            relief="flat", font=T.FONT_BODY, cursor="hand2",
        )
        back.pack(anchor="w")

        W.styled_label(header, "Job Details", style="title").pack(anchor="w",
                                                                   pady=(T.PAD_SM, 0))

    def _build_body(self):
        body = tk.Frame(self, bg=T.BG_DARK)
        body.grid(row=1, column=0, sticky="nsew",
                  padx=T.PAD * 2, pady=(0, T.PAD))
        body.columnconfigure(0, weight=1)

        # ── Info card ────────────────────────────────────────────────
        info_card = W.card_frame(body)
        info_card.pack(fill="x", pady=(0, T.PAD), ipady=T.PAD_SM, ipadx=T.PAD)

        def kv_row(parent, pairs: list[tuple]):
            row = tk.Frame(parent, bg=T.BG_CARD)
            row.pack(fill="x", pady=(4, 0))
            for key, val, color in pairs:
                col = tk.Frame(row, bg=T.BG_CARD)
                col.pack(side="left", padx=(0, T.PAD * 2))
                tk.Label(col, text=key, bg=T.BG_CARD, fg=T.TEXT_SEC,
                         font=T.FONT_SMALL).pack(anchor="w")
                tk.Label(col, text=val, bg=T.BG_CARD, fg=color,
                         font=T.FONT_SUB).pack(anchor="w")

        kv_row(info_card, [
            ("Job ID",    self._job_id,              T.INFO),
            ("Operation", self._op.get("name", ""),  T.TEXT_PRI)
        ])

        # Status badge row
        status_row = tk.Frame(info_card, bg=T.BG_CARD)
        status_row.pack(fill="x", pady=(T.PAD_SM, 0))
        tk.Label(status_row, text="Status", bg=T.BG_CARD, fg=T.TEXT_SEC,
                 font=T.FONT_SMALL).pack(side="left", padx=(0, T.PAD_SM))
        self._status_badge = W.status_badge(status_row, self._status)
        self._status_badge.config(bg=T.BG_CARD)
        self._status_badge.pack(side="left")

        # ── Upload section ───────────────────────────────────────────
        self._upload_card = W.card_frame(body)
        self._upload_card.pack(fill="x", pady=(0, T.PAD),
                               ipady=T.PAD_SM, ipadx=T.PAD)
        tk.Label(self._upload_card, text="Upload Input File",
                 bg=T.BG_CARD, fg=T.TEXT_PRI, font=T.FONT_SUB).pack(anchor="w")
        tk.Label(self._upload_card,
                 text=f"Path: {self._local_path}",
                 bg=T.BG_CARD, fg=T.TEXT_SEC, font=T.FONT_SMALL,
                 wraplength=650, justify="left").pack(anchor="w", pady=(2, T.PAD_SM))

        self._upload_progress_var = tk.StringVar(value="")
        self._upload_progress_lbl = tk.Label(
            self._upload_card,
            textvariable=self._upload_progress_var,
            bg=T.BG_CARD, fg=T.TEXT_SEC, font=T.FONT_SMALL,
        )
        self._upload_progress_lbl.pack(anchor="w")

        self._upload_btn = W.styled_button(
            self._upload_card, "Upload File", command=self._do_upload
        )
        self._upload_btn.pack(anchor="w", pady=(T.PAD_SM, 0))

        # ── Processing section ───────────────────────────────────────
        self._process_card = W.card_frame(body)
        self._process_card.pack(fill="x", pady=(0, T.PAD),
                                ipady=T.PAD_SM, ipadx=T.PAD)
        tk.Label(self._process_card, text="Run Processing",
                 bg=T.BG_CARD, fg=T.TEXT_PRI, font=T.FONT_SUB).pack(anchor="w")
        tk.Label(self._process_card,
                 text="Start the RPC worker operation. "
                      "Available only after a successful upload.",
                 bg=T.BG_CARD, fg=T.TEXT_SEC,
                 font=T.FONT_SMALL).pack(anchor="w", pady=(2, T.PAD_SM))

        self._run_btn = W.styled_button(
            self._process_card, "Start Processing", command=self._do_run
        )
        self._run_btn.pack(anchor="w", pady=(T.PAD_SM, 0))

        self._poll_lbl = tk.Label(
            self._process_card, text="",
            bg=T.BG_CARD, fg=T.TEXT_SEC, font=T.FONT_SMALL,
        )
        self._poll_lbl.pack(anchor="w", pady=(4, 0))

        # ── Result section ───────────────────────────────────────────
        self._result_card = W.card_frame(body)
        self._result_card.pack(fill="x", pady=(0, T.PAD),
                               ipady=T.PAD_SM, ipadx=T.PAD)
        tk.Label(self._result_card, text="Result",
                 bg=T.BG_CARD, fg=T.TEXT_PRI, font=T.FONT_SUB).pack(anchor="w")

        self._result_text = tk.Text(
            self._result_card,
            height=8,
            bg=T.BG_INPUT,
            fg=T.INFO,
            insertbackground=T.TEXT_PRI,
            font=T.FONT_MONO,
            relief="flat",
            state="disabled",
            wrap="word",
        )
        self._result_text.pack(fill="x", pady=(T.PAD_SM, 0))

        self._download_btn = W.styled_button(
            self._result_card, "Download Report…",
            command=self._do_download, variant="secondary",
        )
        self._download_btn.pack(anchor="w", pady=(T.PAD_SM, 0))

        # General status / error label (bottom of body)
        self._msg_var = tk.StringVar()
        self._msg_lbl = tk.Label(
            body,
            textvariable=self._msg_var,
            bg=T.BG_DARK,
            fg=T.WARNING,
            font=T.FONT_BODY,
            wraplength=700,
            justify="left",
            anchor="w",
        )
        self._msg_lbl.pack(fill="x", pady=(T.PAD_SM, 0))

    def _build_footer(self):
        footer = tk.Frame(self, bg=T.BG_CARD, pady=T.PAD_SM)
        footer.grid(row=2, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)

        self._refresh_btn = W.styled_button(
            footer, "⟳  Refresh Status",
            command=self._manual_refresh, variant="ghost",
        )
        self._refresh_btn.pack(side="right", padx=T.PAD)

        self._footer_msg = W.styled_label(footer, "", style="secondary")
        self._footer_msg.pack(side="left", padx=T.PAD)

    # ------------------------------------------------------------------
    # Status-driven UI gating
    # ------------------------------------------------------------------

    def _refresh_ui_for_status(self):
        """Enable / disable sections based on current job status."""
        s = self._status
        status_name = JobStatusEnums(s).name if s in tuple(JobStatusEnums) else str(s)

        # Update badge
        self._status_badge.config(
            text=f"  {status_name}  ",
            fg=T.STATUS_COLORS.get(status_name, T.TEXT_SEC),
        )

        # Upload section
        can_upload = (s == JobStatusEnums.WAITING_FOR_UPLOAD)
        self._upload_btn.config(state="normal" if can_upload else "disabled")

        # Run section
        can_run = (s == JobStatusEnums.READY)
        self._run_btn.config(state="normal" if can_run else "disabled")

        # Result / download section
        completed = (s == JobStatusEnums.COMPLETED)
        self._download_btn.config(state="normal" if completed else "disabled")

        # Footer hint
        hints = {
            JobStatusEnums.WAITING_FOR_UPLOAD: "Upload your file to continue.",
            JobStatusEnums.READY:              "File uploaded. Click 'Start Processing'.",
            JobStatusEnums.PROCESSING:         "Processing… auto-refreshing every 2 s.",
            JobStatusEnums.COMPLETED:          "Job completed. Download the report below.",
            JobStatusEnums.FAILED:             "Job failed. See the result section for details.",
        }
        self._footer_msg.config(text=hints.get(s, ""))

        # Auto-poll while processing
        if s == JobStatusEnums.PROCESSING and not self._polling:
            self._start_polling()
        elif s != JobStatusEnums.PROCESSING:
            self._polling = False

    # ------------------------------------------------------------------
    # Upload
    # ------------------------------------------------------------------

    def _do_upload(self):
        self._upload_btn.config(state="disabled")
        self._upload_progress_var.set("Uploading…")
        self._set_msg("", T.TEXT_SEC)

        def worker():
            try:
                # TODO: self.transfer_client.upload_file(job_id, local_filepath, filename)
                # Must return {"ok": True, "status": "READY"} or raise.
                transfer_client = TransferClient()
                transfer_client.connect()
                result = transfer_client.upload_file(
                    self._job_id, self._local_path
                )
                self.after(0, lambda: self._on_upload_done(result))
            except Exception as exc:
                logger.error(f"Upload failed: {exc}", exc_info=True)
                self.after(0, lambda: self._on_upload_error(str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_upload_done(self, result: dict):
        new_status = result.get("status", JobStatusEnums.READY)
        self._status = new_status
        self._upload_progress_var.set("✓  Upload accepted — job is READY.")
        self._set_msg("", T.TEXT_SEC)
        self._refresh_ui_for_status()
        logger.info(f"Upload succeeded for job {self._job_id}")

    def _on_upload_error(self, msg: str):
        self._upload_progress_var.set("✗  Upload failed.")
        self._upload_btn.config(state="normal")
        self._set_msg(f"Upload error: {msg}", T.DANGER)

    # ------------------------------------------------------------------
    # Run / Processing
    # ------------------------------------------------------------------

    def _do_run(self):
        self._run_btn.config(state="disabled")
        self._set_msg("Sending run request…", T.TEXT_SEC)

        def worker():
            try:
                # TODO: self.api_client.run_job(job_id) → {"job_id", "status": "PROCESSING"}
                result = self.api_client.run_job(self._job_id)
                self.after(0, lambda: self._on_run_accepted(result))
            except Exception as exc:
                logger.error(f"Run request failed: {exc}", exc_info=True)
                self.after(0, lambda: self._on_run_error(str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_run_accepted(self, result: dict):
        self._status = result.get("status", JobStatusEnums.PROCESSING)
        self._set_msg("", T.TEXT_SEC)
        self._poll_lbl.config(text="Polling for result…", fg=T.TEXT_SEC)
        self._refresh_ui_for_status()
        logger.info(f"Run accepted for job {self._job_id}")

    def _on_run_error(self, msg: str):
        self._run_btn.config(state="normal")
        self._set_msg(f"Could not start job: {msg}", T.DANGER)

    # ------------------------------------------------------------------
    # Status polling
    # ------------------------------------------------------------------

    def _start_polling(self):
        self._polling = True
        self._poll_cycle()

    def _poll_cycle(self):
        if not self._polling or not self.winfo_exists():
            return

        def worker():
            try:
                # TODO: self.api_client.get_job_status(job_id)
                data = self.api_client.get_job_status(self._job_id)
                self.after(0, lambda: self._on_poll_result(data))
            except Exception as exc:
                logger.warning(f"Poll error: {exc}")
                self.after(0, lambda: self._on_poll_network_error(str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_poll_result(self, data: dict):
        new_status = data.get("status", self._status)
        status_name = JobStatusEnums(new_status).name if new_status in tuple(JobStatusEnums) else str(new_status)
        self._poll_lbl.config(text=f"Status: {status_name}", fg=T.TEXT_SEC)

        if new_status == self._status and new_status == JobStatusEnums.PROCESSING:
            # still going — schedule next poll
            if self.winfo_exists():
                self.after(_POLL_INTERVAL, self._poll_cycle)
            return

        self._status = new_status
        self._polling = False

        if new_status == JobStatusEnums.COMPLETED:
            self._fetch_result()
        elif new_status == JobStatusEnums.FAILED:
            err = data.get("error") or {}
            msg = err.get("message", "Unknown failure")
            self._show_result({"error": err}, is_error=True)
            self._set_msg(f"Job failed: {msg}", T.DANGER)
            self._refresh_ui_for_status()
        else:
            self._refresh_ui_for_status()

    def _on_poll_network_error(self, msg: str):
        self._poll_lbl.config(text=f"⚠  Poll error: {msg}", fg=T.WARNING)
        if self._polling and self.winfo_exists():
            self.after(_POLL_INTERVAL, self._poll_cycle)

    # ------------------------------------------------------------------
    # Result fetching
    # ------------------------------------------------------------------

    def _fetch_result(self):
        def worker():
            try:
                # TODO: self.api_client.get_job_result(job_id)
                data = self.api_client.get_job_result(self._job_id)
                self.after(0, lambda: self._on_result_loaded(data))
            except Exception as exc:
                logger.error(f"Result fetch failed: {exc}", exc_info=True)
                self.after(0, lambda: self._set_msg(f"Result fetch error: {exc}", T.DANGER))

        threading.Thread(target=worker, daemon=True).start()

    def _on_result_loaded(self, data: dict):
        self._report_fname = data.get("report_filename", "")
        result_obj = data.get("result", {})
        self._show_result(result_obj, is_error=False)
        self._refresh_ui_for_status()
        self._set_msg("✓  Job completed successfully.", T.SUCCESS)
        logger.info(f"Result loaded for job {self._job_id}")

    def _show_result(self, result_obj: dict, is_error: bool):
        """Display result JSON in the read-only text box."""
        pretty = json.dumps(result_obj, indent=2, ensure_ascii=False)
        fg = T.DANGER if is_error else T.INFO
        self._result_text.config(state="normal", fg=fg)
        self._result_text.delete("1.0", "end")
        self._result_text.insert("1.0", pretty)
        self._result_text.config(state="disabled")

    # ------------------------------------------------------------------
    # Report download
    # ------------------------------------------------------------------

    def _do_download(self):
        if not self._report_fname:
            self._set_msg("No report filename available yet.", T.WARNING)
            return

        save_path = filedialog.asksaveasfilename(
            title="Save report",
            initialfile=self._report_fname,
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not save_path:
            return  # cancelled

        self._download_btn.config(state="disabled")
        self._set_msg("Downloading report…", T.TEXT_SEC)

        def worker():
            try:
                # TODO: self.transfer_client.download_report(job_id, report_filename, save_path)
                # Must save the file to save_path and return {"ok": True, "saved_to": str}.
                transfer_client = TransferClient()
                transfer_client.connect()
                result = transfer_client.download_report(
                    self._job_id, self._report_fname, save_path
                )
                self.after(0, lambda: self._on_download_done(result, save_path))
            except Exception as exc:
                logger.error(f"Download failed: {exc}", exc_info=True)
                self.after(0, lambda: self._on_download_error(str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_download_done(self, result: dict, save_path: str):
        self._download_btn.config(state="normal")
        self._set_msg(f"✓  Report saved to: {save_path}", T.SUCCESS)
        logger.info(f"Report downloaded to {save_path}")

    def _on_download_error(self, msg: str):
        self._download_btn.config(state="normal")
        self._set_msg(f"Download failed: {msg}", T.DANGER)

    # ------------------------------------------------------------------
    # Manual refresh
    # ------------------------------------------------------------------

    def _manual_refresh(self):
        self._refresh_btn.config(state="disabled")
        self._set_msg("Refreshing…", T.TEXT_SEC)

        def worker():
            try:
                data = self.api_client.get_job_status(self._job_id)
                self.after(0, lambda: self._apply_refreshed(data))
            except Exception as exc:
                self.after(0, lambda: self._set_msg(f"Refresh error: {exc}", T.DANGER))
            finally:
                self.after(0, lambda: self._refresh_btn.config(state="normal"))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_refreshed(self, data: dict):
        new_status = data.get("status", self._status)
        old_status = self._status
        self._status = new_status
        self._set_msg("", T.TEXT_SEC)

        if new_status == JobStatusEnums.COMPLETED and old_status != JobStatusEnums.COMPLETED:
            self._fetch_result()
        elif new_status == JobStatusEnums.FAILED and old_status != JobStatusEnums.FAILED:
            err = data.get("error") or {}
            self._show_result({"error": err}, is_error=True)

        self._refresh_ui_for_status()
        logger.info(f"Manual refresh: job {self._job_id} → {new_status}")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _set_msg(self, msg: str, color: str = T.TEXT_SEC):
        self._msg_var.set(msg)
        self._msg_lbl.config(fg=color)
