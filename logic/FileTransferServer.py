from logic.logger import get_logger
import socket
import os
import csv
import json
from logic.customenums import *
import threading
from pathlib import Path
from logic.include import *

logger = get_logger("FileTransferServer")

class FileTransferServer():

    def __init__(self, host="127.0.0.1", port=5001):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.host = host
        self.port = port

        self.closed = False
        self._lock = threading.RLock()

    def start(self):
        """Starts the file transfer server."""
        self.sock.bind((self.host, self.port))
        self.sock.listen()
        logger.info("File Transfer Server is running on %s:%d", self.host, self.port)
        while True:
            client, addr = self.sock.accept()

            with self._lock:
                if self.closed:
                    # error sent to the client by exception in FileTransferClient
                    logger.info("Exiting main loop.")
                    return
            # create a new upload thread for each client
            # each will use their own folder
            threading.Thread(target=self.client_handler, args=(client,), daemon=True).start()
                

    def client_handler(self, client:socket.socket):
        data:dict = json.loads(recv_json(client))

        if not data:
            response = {"error": {"code": "NO_DATA", "message": "No data given to the file transfer server, you are not funny."}}
            send_and_close(client, response)
            return 
        
        # I decided to get the file size at first.
        # if it doesn't exists, skip to the operation part
        # This block is for UPLOAD action.
        if(data.get("file_size")):
            if(data.get("file_size") > 10):
                logger.warning("File size exceeded 10mb upload limit, uuid: %s, size: %d", data.get("uuid"), data.get("file_size"))

                response = {"ok": False, "status": JobStatusEnums.FAILED.value, "message": ErrorEnums.FILE_SIZE_LIMIT_EXCEEDED.value}

                send_and_close(client, response)   
                return
            
            # After validating the size, get the full file.
            # If client could come to this step, then it's file is already validated
            response = {"ok": True, "status": JobStatusEnums.WAITING_FOR_UPLOAD.value, "message": "File size is accepted by the server."}
            client.sendall((json.dumps(response) + "\n").encode("utf-8"))

            # now receive the complete file
            data:dict = json.loads(recv_json(client))

        response:dict = None
        # redirect the action based on the type of it
        if data.get("type") == JobStatusEnums.UPLOAD.value:
            response = self.file_upload_worker(data)
            logger.info("File uploaded for job: %s", data.get("uuid"))
        elif data.get("type") == JobStatusEnums.DOWNLOAD.value:
            response = self.report_download_worker(data)
            logger.info("Report downloaded for job: %s", data.get("uuid"))
        
        send_and_close(client, response)

    def close(self):
        """Closes the file transfer server."""
        with self._lock:
            self.closed = True
        self.sock.close()

    def report_download_worker(self, data: dict) -> dict:
        """Reads the requested report file for a job and returns its contents."""
        report_path = Path(f"data/jobs/{data.get('uuid')}/{data.get('filename')}")

        if not report_path.is_file():
            return {"ok": False, "status": ErrorEnums.JOB_NOT_FOUND.value}

        with open(report_path, "r", encoding="utf-8") as file:
            contents = file.read()

        logger.info("Report read completed successfully, uuid: %s", data.get("uuid"))
        return {"ok": True, "contents": contents}

    def file_upload_worker(self, data:dict) -> dict:
        """Receives data about the file for job from socket.
        
        Writes the contents directly.
        
        Args:
            sock: Transfer client socket."""
        # returns a python JSON object

        basename:str = f"data/jobs/{data.get("uuid")}/" + data.get("filename")

        # make sure that the dicretory exists
        if not Path(basename).parent.is_dir():
            return {"ok": False, "status": ErrorEnums.JOB_NOT_FOUND.value}

        with open(basename, "w", encoding="utf-8") as file:
            file.write(data.get("contents"))

        job_data_file = f"data/jobs/{data.get("uuid")}/job_data.json"

        # read the contents of the job_data
        with open(job_data_file, "r", encoding="utf-8") as file:
            job_data:dict = json.load(file)

        # update the contents
        job_data["status"] = JobStatusEnums.READY.value
        # write the contents back
        with open(job_data_file, "w", encoding="utf-8") as file:
            json.dump(job_data, file, indent=2)

        logger.info("File write completed successfully, uuid: %s", data.get("uuid"))

        return {"ok": True, "status": JobStatusEnums.READY.value}
    
def is_csv(filename):
    try:
        with open(filename, "r", newline="", encoding="utf-8-sig") as file:
            csv.Sniffer().sniff(file.read(4096))
        return True
    except (OSError, UnicodeDecodeError, csv.Error):
        return False

def send_and_close(client, payload):
    """Send a message to client before closing it.
    
    Args:
        client: Client to send the message and close connection of.
        payload: The message to be sent. In dictionary format."""
    client.sendall((json.dumps(payload) + "\n").encode("utf-8"))

    try:
        client.close()
    except Exception:
        logger.warning("Client is already closed.")