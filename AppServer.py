from logic.logger import get_logger
from logic.server import start
import sys

# Main server starter module.
# Works from command line and takes host, port optional parameters.
# Default parameters are host="0.0.0.0" and port=5000

logger = get_logger("AppServer")

logger.info("Starting Server application")

try:
    if len(sys.argv) > 1:
        if(len(sys.argv) == 2):
            start(host=sys.argv[1])
        elif (len(sys.argv) == 3):
            start(host=sys.argv[1], port=int(sys.argv[2]))
        else:
            raise Exception("Usage: python3 AppServer.py <hostname> <port>\n" \
            "where hostname and port are optional arguments.")
    
    elif len(sys.argv) == 1:
        start()
    else:
        raise Exception("Usage: python3 AppServer.py <hostname> <port>" \
        "\n where hostname and port are optional arguments.")

except KeyboardInterrupt as k:
    logger.info("Forcing termination from terminal...")
except Exception as e:
    logger.warning("Exception thrown= %s", e)