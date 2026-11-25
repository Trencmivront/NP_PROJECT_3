import socket
import json
import os
from logic.customenums import *

class TransferClient():
    def __init__(self, host="127.0.0.1", port=5001):
        self.host = host
        self.port = port

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def connect(self):
        self.sock.connect((self.host, self.port))

    def upload_file(self, job_id, filepath, filename) -> dict: 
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
        self.sock.send(json.dumps(payload).encode("utf-8"))
                                                                                                                                                                                        
        # Wait for server response                                                                                                                                                     
        response = recv_json(self.sock)

        # The server accepted the file size, so now send the full content
        if(response.get("ok")):
            payload = {
                "uuid":     job_id,
                "filename": filename,
                "contents": contents,
                "type": JobStatusEnums.UPLOAD.value
            }

            # resend the object
            self.sock.send(json.dumps(payload).encode("utf-8"))
                                                                                                                                                                                            
            # get the result response                                                                                                                                                     
            response = recv_json(self.sock)

        # close the connection, one shot
        self.close()                                                                                                                                
        return json.loads(response)

    def download_report(self):
        pass

    def close(self):
        self.sock.close()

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