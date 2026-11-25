from logic.logger import get_logger
import socket
import os
import csv
import json
from logic.customenums import *
import threading
from pathlib import Path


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
            threading.Thread(target=self.file_upload_worker, args={client}, daemon=True).start
                

    def client_handler(self, client:socket.socket):
        data:dict = recv_json(client)

        if not data:
            return {"error": {"code": "NO_DATA", "message": "No data given to the file transfer server, you are not funny."}}
        
        # I decided to get the file size at first.
        if(data.get("file_size") > 10):
            logger.warning("File size exceeded 10mb upload limit, uuid: %s, size: %d", data.get("uuid"), data.get("file_size"))

            response = {"ok": False, "status": JobStatusEnums.FAILED.value, "message": ErrorEnums.FILE_SIZE_LIMIT_EXCEEDED.value}
            client.sendall(json.dumps(response).encode("utf-8"))
            return
        # After validating the size, get the full file.
        # If client could come to this step, then it's file is already validated

        # redirect the action based on the type of it
        if data.get("type") == JobStatusEnums.UPLOAD.value:
            self.file_upload_worker(data)

    def close(self):
        """Closes the file transfer server."""
        with self._lock:
            self.closed = True
        self.close()

    def report_download_worker(self):
        pass

    def file_upload_worker(self, data:dict) -> dict:
        """Receives data about the file for job from socket.
        
        Writes the contents directly.
        
        Args:
            sock: Transfer client socket."""
        # returns a python JSON object


        basename:str = f"/jobs/{data.get("uuid")}/" + data.get("filename")

        # make sure that the dicretory exists
        if not Path(basename).is_dir():
            return {"ok": False, "status": ErrorEnums.JOB_NOT_FOUND.value}

        with open(basename, "w") as file:
            file.write(data.get("contents"))

        job_data_file = f"/jobs/{data.get("uuid")}/job_data.json"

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