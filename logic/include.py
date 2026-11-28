import socket

def recv_json(sock: socket.socket) -> str:
    """Reads json message from the socket and sends it as string.
    
    Args:
        sock: The client socket to reveive json data from."""
    data = bytearray()

    while True:
        chunk = sock.recv(1024)
        if not chunk:
            raise ConnectionError("Socket closed before a complete JSON message arrived")

        data.extend(chunk)

        newline = data.find(b"\n")
        if newline != -1:
            message = data[:newline]
            return message.decode("utf-8")