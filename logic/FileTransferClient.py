import socket
import json
import os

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
        file_size = os.path.getsize(filepath)  # in bytes                                                                                                                              
                                                                                                                                                                                        
        with open(filepath, "r", encoding="utf-8") as f:
            contents = f.read()

        payload = {
            "uuid":     job_id,
            "filename": filename,
            "file_size": file_size,
            "contents": contents
        }

        # Send JSON payload
        self.sock.send(json.dumps(payload).encode("utf-8"))
                                                                                                                                                                                        
        # Wait for server response                                                                                                                                                     
        response = self.sock.recv(1024).decode("utf-8")
        # close the connection, one shot
        self.close()                                                                                                                                
        return json.loads(response)

    def download_report(self):
        pass

    def close(self):
        self.sock.close()