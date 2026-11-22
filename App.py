# This file is only for running the application from root folder. It has no other purpose.
from logic.logger import get_logger
from gui.Main import Main

logger = get_logger("App")

logger.info("Starting Chat application")
main = Main()
main.mainloop()
