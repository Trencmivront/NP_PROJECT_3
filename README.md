# Network Project 3
This project features a file processin server and client. Three different servers running on the Server computer:
- **server:** Main server. Processes simple JSON <-> JSON requests. Communicates with RPCWorker to run jobs.
- **FileTransferServer:** Gets files from FileTransferClient, and sends reports to FileTransferClient. Files will be downloaded to folder related to that project.
- **RPCWorker:** A TCP server that processes files and writes results. It takes commands from the main server.

## Required python libraries
You must install these libraries to use this application.
Install by either using *pip, pipx* for Windows, Linux and MacOS or system wide *apt* (or another package manager) for Linux.
- flask
- tkinter
- logger
- json
- requests
- uuid
- pathlib
- csv

As described in project, AI usage is allowed for GUI. So, I did use AI for GUI. AI is also used to help solve problems in code, but not full code generation for logical part (server, client etc.).

## Starting the server
Starts main server, file transfer server and rpc-worker server.
Start the server before starting the main app.
```bash
    python3 AppServer.py
    # Where `host` and `port` values are optional.
    python AppServer.py <host>
    python AppServer.py <host> <port>
```

## Running the main application

```bash
    python3 App.py
```

## Default addressess/ports 
- **Server:** 0.0.0.0:5000 (can be changed from terminal command)
- **ApiClient:** Connects to server at localhost:5000
- **FileTransferServer:** 127.0.0.1:5001
- **FileTransferClient:** Connects to server at 127.0.0.1:5001
- **RPCWorker:** 127.0.0.1:5002

## API endpoints
All API endpoints return *error* payload on problems, as described in the Project 3 description PDF.
- **GET /api/operations ->** Returns existing job options from server database.
- **POST /api/jobs ->** Gets a response containing operation and filename. Checks file extension and operation match. Assigns new UUID, generates a folder named with generated UUID, writes job data into that folder in JSON format.
- **POST /api/jobs/<job_id>/run ->** Gets the path parameter job_id. Checks existance of the job using the job_id. If job exists with the file that is going to be processed, sends TCP JSON payload to the RPCWorker to run the job.
- **GET /api/jobs/<job_id> ->** Returns contents of job_data.json file, if exists. 
- **GET /api/jobs/<job_id>/result ->** Returns status of job, result of process and report filename.

## TCP Framing?
What is TCP Framing?
I will just simply explain how does TCP servers communicate with each other.

See the `include.py` file located under `logic` folder. That file has only one function with one mission and that is receiving JSON format data from TCP sockets, and sending them as string.

### FileTransferClient <-> FileTransferServer
- Uploading file:
1) The client takes `file_path` and `job_id` parameters from the user. 
2) The client gets the size of the file and base name, sends them in a JSON body to validate the file size.
3) Server checks the file size, in a different thread for each client. Either returns accepted or rejected response based on the file size exceeding the limited size.
4) The client checks response received from the server. If the response is not `ok`, it redirects the response to the user. Else, it will send full file content in the JSON body, with the request type constant as well.
5) Server runs the upload_worker on that client socket and receives file, writes it into the related job folder with UUID.

- Downloading report:
1) Since existance of `file_size` value is checked, if it doesn't exists that block is skipped in FileTransferServer. After that, remaining operations are similar to the uploading file operations but this time the server sends file to the client.

### Server <-> RPCWorker 
- Running a job:
1) The server checks if the job and its input file exist, then opens a TCP connection to `RPCWorker`.
2) The server increments `request_id` and sends a JSON payload containing `request_id`, `job_id`, `operation`, and `input_file`.
3) `RPCWorker` accepts the connection in a new thread for each client, reads the JSON payload, and checks if `input_file` exists. If not, it sends back an error response and closes the connection.
4) Otherwise, `RPCWorker` updates job status to `PROCESSING`, runs `txt_work` or `csv_summary` based on `operation`, and if a valid result is returned, updates job status to `COMPLETED` and sends back an `ok` response with `request_id` and `report_name`. If `result` is `None`, it sends back an error response.
5) The server checks the `ok` value in the response: if `True`, it returns `PROCESSING`, else it returns `FAILED`, and closes the socket.

### RPCMessage Format
All RPC messages are newline-delimited JSON strings (`\n`).

- **Request (`Server -> RPCWorker`):**
```json
{
  "request_id": 1,
  "job_id": "<uuid>",
  "operation": "<operation>",
  "input_file": "data/jobs/<uuid>/<filename>"
}
```

- **Success Response (`RPCWorker -> Server`):**
```json
{
  "request_id": 1,
  "ok": true,
  "report_name": "text_report.json | csv_report.json"
}
```

- **Error Response (`RPCWorker -> Server`):**
```json
{
  "request_id": 1,
  "ok": false,
  "error": {
    "code": "<error code>",
    "message": "<Error description>"
  }
}
```

## Maximum file size (the funny header)
it is 10 mb (or was it mib?).

## File/Log locations
All locations are relative to the project root directory.
- Job folders are located under "data/jobs". Each job has its own folder named with their own UUID.
- Database (stored operations) file is in "data/db.json".
- Logs are written in "logs" folder.


Design notes explaining the module responsibilities, job-status transitions, JSON message formats, concurrency
approach, operation dispatch/allowlist, and error handling