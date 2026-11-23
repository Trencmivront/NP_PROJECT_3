from logic.logger import get_logger
import socket
import os
import csv
import json
from customenums import *
import threading

logger = get_logger("FileTransferServer")

class FileTransferServer():

    def __init__(self, host="127.0.0.1", port=5001):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.host = host
        self.port = port

        self.closed = False
        self._lock = threading.RLock()

    def start(self):
        self.sock.bind((self.host, self.port))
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


    def close(self):
        """Closes the file transfer server."""
        with self._lock:
            self.closed = True
        self.close()

    def report_download_worker(self):
        pass

    def file_upload_worker(self, sock:socket.socket):
        # returns a python JSON object
        data:dict = recv_json(sock)

        if not data:
            return

        basename:str = f"/jobs/{data.get("uuid")}/" + data.get("filename")

        if(data.get("file_size") > 10):
            logger.warning("File size exceeded 10mb upload limit, uuid: %s, size: %d", data.get("uuid"), data.get("file_size"))
            # remove the file, not really efficient.
            os.remove(basename)

            data = {"ok": False, "status": JobStatusEnums.FAILED.name, "message": ErrorEnums.FILE_SIZE_LIMIT_EXCEEDED.value}
            sock.send(json.dumps(data).encode())
            return

        # make sure that the dicretory exists
        os.makedirs(os.path.dirname(basename), exist_ok=True)
        
        with open(basename, "w") as file:
            file.write(data.get("contents"))

        logger.info("File write completed successfully, uuid: %s", data.get("uuid"))
        data = {"ok": True, "status": JobStatusEnums.READY.name}

        sock.send(json.dumps(data).encode())


def is_csv(filename):
    try:
        with open(filename, "r", newline="", encoding="utf-8-sig") as file:
            csv.Sniffer().sniff(file.read(4096))
        return True
    except (OSError, UnicodeDecodeError, csv.Error):
        return False

def recv_json(sock:socket.socket):
    recv = sock.recv(1024).decode("utf-8")
    json_string = ""
    
    with sock as s:
        while(recv):

            json_string += recv
            recv = s.recv(1024).decode("utf-8")

    return json.loads(recv)