#NOTE: This is the same file I've been using in my projects.
# only the threading part was removed as it was colliding with tkinter threads
import tkinter as tk
from logic.logger import get_logger
from . import cache

logger = get_logger("WindowHandler")

# Same window handler instance from previous project (1).
# I updated it to meet the Tkinter thread safety standarts

def switch_panel(root, panel_class=None, *args, **kwargs):
    try:
        if panel_class is None:
            cache.pop()  # Pop only for back navigation
            panel_class = cache.get_last_frame()

            if not panel_class:
                from gui.panels.MainPanel import MainPanel
                panel_class = MainPanel
        else:
            cache.push(panel_class)

        old_panel = getattr(root, "current_panel", None)
        logger.info("Switching panel to %s", panel_class.__name__)

        bg_color = root.cget("bg")
        loading_label = tk.Label(
            root,
            text="Loading...",
            font=("Helvetica", 14),
            bg=bg_color,
            fg="#94a3b8",
        )
        loading_label.pack(expand=True)
        root.update_idletasks()

        if old_panel is not None:
            old_panel.destroy()

        root.current_panel = panel_class(root, *args, **kwargs)
        loading_label.destroy()
        root.current_panel.pack(expand=True, fill="both")

    except Exception:
        logger.exception(
            "Error switching panel to %s",
            getattr(panel_class, "__name__", panel_class),
        )
        if "loading_label" in locals() and loading_label.winfo_exists():
            loading_label.destroy()