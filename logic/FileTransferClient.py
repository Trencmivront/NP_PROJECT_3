import socket
import json
import os
from logic.customenums import *
from logic.include import *

class TransferClient():
    def __init__(self, host="127.0.0.1", port=5001):
        self.host = host
        self.port = port

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def connect(self):
        self.sock.connect((self.host, self.port))

    def upload_file(self, job_id, filepath) -> dict: 
        """Read a file and send it to the server as JSON."""

        filename = os.path.basename(filepath)
        file_size = os.path.getsize(filepath) / (1024*1024) # in mb                                                                                                                              
                                                                                                                                                                                        
        with open(filepath, "r", encoding="utf-8") as f:
            contents = f.read()

        payload = {
            "uuid":     job_id,
            "filename": filename,
            "file_size": file_size
        }

        # Send JSON payload
        self.sock.send((json.dumps(payload) + "\n").encode("utf-8"))
                                                                                                                                                                                        
        # Wait for server response                                                                                                                                                     
        response:dict = json.loads(recv_json(self.sock))

        # The server accepted the file size, so now send the full content
        if(response.get("ok")):
            payload = {
                "uuid":     job_id,
                "filename": filename,
                "contents": contents,
                "type": JobStatusEnums.UPLOAD.value
            }

            # resend the object
            self.sock.send((json.dumps(payload) + "\n").encode("utf-8"))
                                                                                                                                                                                            
            # get the result response                                                                                                                                                     
            response:dict = json.loads(recv_json(self.sock))

        # close the connection, one shot
        self.close()                                                                                                                                
        return response

    def download_report(self, job_id, report_filename, save_path) -> dict:
        """Request a report file from the server and save it to save_path."""

        payload = {
            "uuid": job_id,
            "filename": report_filename,
            "type": JobStatusEnums.DOWNLOAD.value
        }

        # Send JSON payload
        self.sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))

        # Wait for server response
        response: dict = json.loads(recv_json(self.sock))

        if response.get("ok"):
            parent = os.path.dirname(str(save_path))
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(response.get("contents", ""))

            self.close()
            return {"ok": True, "saved_to": str(save_path)}

        self.close()
        return response

    def close(self):
        self.sock.close()