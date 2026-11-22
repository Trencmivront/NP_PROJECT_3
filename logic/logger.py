#NOTE: This is the same file as used in NP_PROJECT_2 and NP_PROJECT_1
# with only little modifications
import os
import logging
from tkinter import messagebox
from logging.handlers import RotatingFileHandler

# instead of reimplementing a new logger file, I took the logger file I wrote from Project 1.
# I simplified this file. Removed settings checks and debug window handler.

# Project directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")

# Ensure the logs directory exists
os.makedirs(LOG_DIR, exist_ok=True)

# the location of log files
APP_LOG_FILE = os.path.join(LOG_DIR, "app.log")
ERROR_LOG_FILE = os.path.join(LOG_DIR, "error.log")

class AppLogsFilter(logging.Filter):
    """Filter that allows only non-error log records (DEBUG, INFO, WARNING)."""
    def filter(self, record):
        return record.levelno < logging.ERROR

class CustomErrorHandler(RotatingFileHandler):
    def __init__(self, filename, mode = "a", maxBytes = 0, backupCount = 0, encoding = None, delay = False, errors = None):
        super().__init__(filename, mode, maxBytes, backupCount, encoding, delay, errors)

    def emit(self, record):
        # display error popup here before emitting
        messagebox.showerror(record.levelname, record.getMessage())
        super().emit(record)

# we set up values in base logger.
_root_logger = logging.getLogger()
_root_logger.setLevel(logging.DEBUG)

def setup_logging():
    """Configures the logging system with separated app and error logs.
    
    app_handler writes into default log file while error_handler writes into error log file.
    This makes easier to read application errors when needed and if there are any.
    """
    if _root_logger.handlers:
        return

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler for app logs (DEBUG, INFO, WARNING only)
    _app_handler = RotatingFileHandler(
        APP_LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    _app_handler.setLevel(logging.INFO)
    # Filter for app_handler because it won't write error logs.
    _app_handler.addFilter(AppLogsFilter())
    _app_handler.setFormatter(formatter)
    # Adding log handler object. It writes logs into selected file.
    _root_logger.addHandler(_app_handler)

    # File handler for error logs (ERROR and CRITICAL only)
    _error_handler = CustomErrorHandler(
        ERROR_LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    _error_handler.setLevel(logging.ERROR)
    _error_handler.setFormatter(formatter)
    _root_logger.addHandler(_error_handler)

    # Console log handler
    _console_handler = logging.StreamHandler()
    _console_handler.setLevel(logging.DEBUG)
    _console_handler.setFormatter(formatter)
    _root_logger.addHandler(_console_handler)

def get_logger(name=None):
    """Retrieve a configured logger."""
    setup_logging()
    # return the configured logger
    # name is name if name is not None or name will be "app".  name ( ) <- human
    #                                                             \_\|
    #                                                                |
    #                                                               / \
    return logging.getLogger(name if name else "app")


# Initialize logging immediately on import
setup_logging()
app_logger = get_logger("app")
error_logger = get_logger("error")
