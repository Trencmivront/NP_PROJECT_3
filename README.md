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

## Module Responsibilities
- **AppServer.py / App.py:** Entry points for starting the backend servers and the Tkinter GUI application.
- **logic/server.py:** Main Flask HTTP API server. Validates job requests against `data/db.json`, manages job folders/metadata, and sends run commands to `RPCWorker`.
- **logic/FileTransferServer.py & logic/FileTransferClient.py:** Handle TCP file uploads (client -> server) and report downloads (server -> client) with file size validation.
- **logic/RPCWorker.py:** TCP worker that receives job execution requests from `server.py`, runs the requested operation, updates job status, and writes the output report.
- **logic/ApiClient.py:** HTTP client used by the GUI to communicate with `server.py`.
- **logic/include.py:** Shared TCP framing helper for reading newline-delimited JSON messages from sockets.
- **logic/customenums.py:** Defines `JobStatusEnums` (job states and transfer types) and `ErrorEnums` (standard error messages).
- **logic/logger.py, logic/cache.py, logic/WindowHandler.py, logic/MonitorServer.py:** Logging (`logic/logs/app.log`, `logic/logs/error.log`), local caching, GUI panel navigation, and monitoring.
- **gui/:** Tkinter frontend (`Main.py`, `panels/`, `components/`, `widgets.py`, `theme.py`).

## Job-Status Transitions
Job statuses are defined in `JobStatusEnums` (`logic/customenums.py`):
1. **`WAITING_FOR_UPLOAD` (5):** Set by `server.py` when a job is created via `POST /api/jobs`.
2. **`READY` (1):** Set by `FileTransferServer` after the input file is uploaded and saved to the job folder.
3. **`PROCESSING` (2):** Set by `RPCWorker` when it starts executing the job (also returned by `POST /api/jobs/<job_id>/run`).
4. **`COMPLETED` (4):** Set by `RPCWorker` when processing succeeds and the report file is written.
5. **`FAILED` (3):** Returned when file size validation fails, an operation fails, or `RPCWorker` returns `ok: false`.

*(Note: `UPLOAD` (6) and `DOWNLOAD` (7) in `JobStatusEnums` are used as request `type` constants between `FileTransferClient` and `FileTransferServer`.)*

## JSON Message Formats
All TCP messages use newline-delimited JSON (`\n`). See **RPCMessage Format** above for `Server <-> RPCWorker` payloads.

- **FileTransferClient -> FileTransferServer (Size Check):**
```json
{
  "job_id": "<uuid>",
  "filename": "<basename>",
  "file_size": 1234
}
```
- **FileTransferClient -> FileTransferServer (Upload / Download):**
```json
{
  "type": 6,
  "job_id": "<uuid>",
  "filename": "<basename>",
  "content": "<file content>"
}
```
*(For download, `type` is `7` and `content` is omitted.)*

- **HTTP API Error Response (`server.py`):**
```json
{
  "error": {
    "code": "<status or error code>",
    "message": "<Error description>"
  }
}
```

## Concurrency Approach
- `server.py` starts `FileTransferServer` and `RPCWorker` in background daemon threads (`threading.Thread(..., daemon=True)`).
- Both `FileTransferServer` and `RPCWorker` spawn a new daemon thread for each incoming TCP client connection (`client_handler`).
- `threading.RLock()` is used in `FileTransferServer`, `RPCWorker`, and `server.py` to synchronize access to shared state and job files.
- `WindowHandler.py` avoids spawning threads so it does not collide with Tkinter's main loop.

## Operation Dispatch & Allowlist
- Allowed operations are defined in `data/db.json`:
  - `text_report` (`.txt`): returns `character_count`, `word_count`, and `line_count`.
  - `csv_summary` (`.csv`): returns `data_row_count` (excluding header) and a summary for each column.
- `server.py` validates `POST /api/jobs` against `data/db.json` to ensure the requested `operation` exists and matches the uploaded file's extension.
- `RPCWorker.py` dispatches `operation` to `txt_work` (`text_report`) or `csv_summary` (`csv_summary`), and returns an error if the operation is unknown or produces `None`.

## Error Handling
- Standard error strings are centralized in `ErrorEnums` (`logic/customenums.py`), including `INVALID_CSV`, `JOB_NOT_READY`, `INVALID_REQUEST`, `FILE_SIZE_LIMIT_EXCEEDED`, and `JOB_NOT_FOUND`.
- `server.py` returns JSON error payloads with appropriate HTTP status codes (e.g., `400`, `404`, `409`).
- `FileTransferServer` and `RPCWorker` return `{"ok": false, ...}` JSON responses on failure and log exceptions/errors via `logic/logger.py` to `logic/logs/error.log`.


## Screenshots

### Main Menu & Operations
- **Main Menu:** The main screen of the application showing navigation options.
  ![Main Menu](ss/main_menu.png)

- **Operations Database:** Available operations loaded from `data/db.json`.
  ![Operations Database](ss/operations_db.png)

### Text Report Workflow
- **Create Text Job:** Selecting the `text_report` operation and choosing a `.txt` file.
  ![Create Text Job](ss/create_text_job.png)

- **Text Job Created:** Job created with a new UUID and status `WAITING_FOR_UPLOAD`.
  ![Text Job Created](ss/text_job_created.png)

- **Text File Uploaded:** Input `.txt` file uploaded to the server; status updated to `READY`.
  ![Text File Uploaded](ss/text_file_uploaded.png)

- **Text Job Completed:** `RPCWorker` finished processing the `.txt` file; status updated to `COMPLETED`.
  ![Text Job Completed](ss/text_job_completed.png)

- **Download Text Report:** Downloading the generated text report from `FileTransferServer`.
  ![Download Text Report](ss/download_text_report.png)

- **Text File Report:** Contents of the generated `text_report.json` output.
  ![Text File Report](ss/text_file_report.png)

### CSV Summary Workflow
- **Create CSV Job:** Selecting the `csv_summary` operation and choosing a `.csv` file.
  ![Create CSV Job](ss/create_csv_job.png)

- **CSV Job Created:** Job created with a new UUID and status `WAITING_FOR_UPLOAD`.
  ![CSV Job Created](ss/csv_job_created.png)

- **CSV File Uploaded:** Input `.csv` file uploaded to the server; status updated to `READY`.
  ![CSV File Uploaded](ss/csv_job_uploaded.png)

- **CSV Job Completed:** `RPCWorker` finished processing the `.csv` file; status updated to `COMPLETED`.
  ![CSV Job Completed](ss/csv_job_completed.png)

- **Test CSV File:** Sample `.csv` input file used for testing.
  ![Test CSV File](ss/test_csv_file.png)

- **CSV File Report:** Contents of the generated `csv_report.json` output.
  ![CSV File Report](ss/csv_file_report.png)
