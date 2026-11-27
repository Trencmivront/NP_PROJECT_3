import socket
import threading
import json
from pathlib import Path
from logic.include import *
from logic.customenums import *

from logic.logger import get_logger

logger = get_logger("RPCWorker")

_JOBS_FOLDER = "data/jobs"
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
        self.sock.listen()
        while True:
            client, addr = self.sock.accept()

            with self._lock:
                if self.closed:
                    # error sent to the client by exception in FileTransferClient
                    logger.info("Exiting RPCWorker loop.")
                    return
            
            # create a new work thread for each client
            threading.Thread(target=self.client_handler, args=(client,), daemon=True).start()

    def client_handler(self, sock):
        """Handles server requests.
        
        Runs the work based on the operation type. Writes results to disk and sends a simple data to the server."""
        response:dict = json.loads(recv_json(sock))

        if(not response.get("input_file") and not Path(response.get("input_file")).is_file()):

            logger.info("Invalid path for request: %s", response.get("request_id"))
            request = {"request_id": response.get("request_id"),"ok": False,"error": {"code": ErrorEnums.INVALID_REQUEST.value,"message":"Given path is invalid."}}
            sock.sendall((json.dumps(request) + "\n").encode("utf-8"))

            try:
                sock.close()
            except Exception as e:
                logger.error("Error while closing the connection.")

            return

        result:dict = {}

        if(response.get("operation") == "text_report"):
            # send the request first so that server knows if it is accepted or not
            request = {"request_id":response.get("request_id"), "ok": True, "report_name": _TXT_REPORT_FILE_NAME}
            sock.sendall((json.dumps(request) + "\n").encode("utf-8"))

            # IF HE ASKS FOR RESULT, AND "PROCESSING" STATE AT THE SAME TIME, HOW IS MY TCP CONNECTION SHOULD SEND THEM?
            result = self.txt_work(file_path=response.get("input_file"))

        elif(response.get("operation") == "csv_summary"):
            #TODO: implement this block
            pass

        if result:
            # read the contents of the job_data
            job_data_file = Path(_JOBS_FOLDER) / str(response.get("job_id")) / "job_data.json"          
            with open(job_data_file, "r", encoding="utf-8") as file:
                job_data:dict = json.load(file)

            # update the contents
            job_data["status"] = JobStatusEnums.COMPLETED.value
            # write the contents back
            with open(job_data_file, "w", encoding="utf-8") as file:
                json.dump(job_data, file, indent=2)

        try:
            sock.close()
        except Exception as e:
            logger.error("Error while closing the connection.")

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

    def csv_summary():
        #TODO: implement this block
        pass
        
    def close(self):
        """Closes the file rpc server."""
        with self._lock:
            self.closed = True
        self.sock.close()