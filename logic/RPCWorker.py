import socket
import threading
import json
from pathlib import Path

from logic.logger import get_logger

logger = get_logger("RPCWorker")

_TXT_REPORT_FILE_NAME = "text_report.json"
_CSV_REPORT_FILE_NAME = "csv_report.json"

class RPCWorker():
    def __init__(self, host="127.0.0.1", port=5002):
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
            self.host = host
            self.port = port
    
            self.closed = False
            self._lock = threading.RLock()
    
    def start(self):
        """Starts the RPCWorker server"""
        self.sock.bind((self.host, self.port))
        while True:
            client, addr = self.sock.accept()

            with self._lock:
                if self.closed:
                    # error sent to the client by exception in FileTransferClient
                    logger.info("Exiting RPCWorker loop.")
                    return
            
            # create a new work thread for each client
            threading.Thread(target=self.client_handler, args={client}, daemon=True).start()

    def client_handler(self, sock:socket.socket):
        response = recv_json(sock)
        """        payload = {"request_id": request_id,
                   "job_id": uuid,
        }"""

        if(not Path.is_file(response.get("input_file"))):

            logger.info("Invalid path for request: %s", id)
            return {"request_id":id,"ok":False,"error":{"code":"INVALID_PATH","message":"Given path is invalid."}}

        if(response.get("operation") == "text_report"):

            result = self.txt_work(file_path=response.get("input_file"))
            request = {"request_id":response.get("request_id"), "ok": True, "result": result, "report_name": _TXT_REPORT_FILE_NAME}

            sock.sendall(json.dumps(request).encode("utf-8"))

    def txt_work(self, file_path:str) -> dict:

        with open(file_path, "r", encoding="utf-8") as file:
            file_contents = file.read()
            # get the line array count
            line_count = len(file_contents.splitlines())
            # get the length of word array
            word_count = len(file_contents.split())

            character_count = len(file_contents)

            result = {"line_count": line_count, "character_count": character_count, "word_count": word_count}
            folder = Path(file_path).parent

            report_file = folder / _TXT_REPORT_FILE_NAME

            with open(report_file, "w", encoding="utf-8") as file:
                logger.info("File write: %s", report_file)
                json.dump(result, file, indent=2)

            return result
        
    def close(self):
        """Closes the file rpc server."""
        with self._lock:
            self.closed = True
        self.close()

def recv_json(sock:socket.socket):
    """Receives data fro socket connection and converts it to python JSON object (dict).

    Blocks the main flow until the data is received.
    
    Args:
        sock: Socket connection object."""
    
    recv = sock.recv(1024).decode("utf-8")
    json_string = ""
    
    with sock as s:
        while(recv):

            json_string += recv
            recv = s.recv(1024).decode("utf-8")

    return json.loads(recv)