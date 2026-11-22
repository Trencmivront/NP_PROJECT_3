import tkinter as tk
from gui import theme as T
from gui.panels.MainPanel import MainPanel
from logic.logger import get_logger

logger = get_logger("Main")


class Main(tk.Tk):
    """Root Tk window for the File Processing Service client.

    Responsibilities
    ----------------
    * Configure the top-level window (title, size, background, icon).
    * Keep a reference to the currently displayed panel in ``current_panel``.
    * Open the application on :class:`~gui.panels.MainPanel.MainPanel`.

    Panel switching is fully delegated to
    :func:`logic.WindowHandler.switch_panel`.
    """

    # Minimum window dimensions
    MIN_WIDTH  = 800
    MIN_HEIGHT = 600

    def __init__(self):
        super().__init__()
        logger.info("Initialising main window")

        self._configure_window()
        self._apply_theme()

        # WindowHandler reads/writes this attribute
        self.current_panel: tk.Widget | None = None

        self._show_initial_panel()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _configure_window(self):
        self.title("File Processing Service")
        self.geometry(f"{self.MIN_WIDTH}x{self.MIN_HEIGHT}")
        self.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)
        # Centre the window on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - self.MIN_WIDTH)  // 2
        y = (self.winfo_screenheight() - self.MIN_HEIGHT) // 2
        self.geometry(f"+{x}+{y}")
        self.resizable(True, True)

    def _apply_theme(self):
        """Apply dark-slate colour scheme to the root window and ttk widgets."""
        self.configure(bg=T.BG_DARK)

        style = tk.ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass  # fall back to whatever is available

        style.configure(".",
                        background=T.BG_DARK,
                        foreground=T.TEXT_PRI,
                        font=T.FONT_BODY)
        style.configure("TScrollbar",
                        troughcolor=T.BG_CARD,
                        background=T.BORDER)
        style.configure("TSeparator",
                        background=T.BORDER)
        style.map("TScrollbar",
                  background=[("active", T.ACCENT)])

    def _show_initial_panel(self):
        """Instantiate and display the first panel (MainPanel)."""
        try:
            self.current_panel = MainPanel(self)
            self.current_panel.pack(expand=True, fill="both")
            logger.info("MainPanel displayed")
        except Exception as exc:
            logger.error(f"Failed to display MainPanel: {exc}", exc_info=True)
