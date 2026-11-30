# example codes used from week9 (06a-flask-restAPI-server)
from flask import Flask, request, jsonify, json
from logic.customenums import *
from logic.logger import get_logger
import uuid
from pathlib import Path
from logic.FileTransferServer import FileTransferServer
from logic.RPCWorker import RPCWorker
import socket
from threading import RLock, Thread
from logic.include import *
_JOBS_FOLDER = "data/jobs"
_RPC_WORKER_HOST = "127.0.0.1"
_RPC_WORKER_PORT = 5002


server = Flask("server")
logger = get_logger("server")
# Controller for request id to prevent deadlock.
request_lock = RLock()
request_id = 0

def start(host="0.0.0.0", port=5000):
    """Starts the server.
    
    Args:
        host: hostname of the server.
        port: port of the server."""

    # start the file transfer server
    Thread(target=FileTransferServer().start, daemon=True).start()
    # start the RPCWorker server
    Thread(target=RPCWorker().start, daemon=True).start()
    
    global server
    server.run(host=host, port=port)

# name, accepted extension, and description
@server.route("/api/operations", methods=["GET"])
def get_operations():
    """Returns existing job options."""

    with open("data/db.json", "r") as file:  
        return jsonify(json.load(file)), 200

@server.route("/api/jobs", methods=["POST"])
def create_job():
    """Checks if the selected file extension is valid for
    the selected job then generates a job id and sends to the user.
    
    Jobs are saved as json file for each job. Because there is no
    database and writing to same file has so many problems."""

    # get required values from request
    # if no request, set it to be empty
    data:dict = request.get_json() or {}
    operation:str = data.get("operation") or ""
    filename:str = data.get("filename") or ""

    # for each case, we generate a job_id and return same response
    if(filename and operation and ((operation == "text_report" and filename.endswith(".txt"))
       or (operation == "csv_summary" and filename.endswith(".csv")))):
        
        job_id = str(uuid.uuid4())

        job_folder = Path(_JOBS_FOLDER) / job_id

        # generate a new uuid for each collision.
        # I know it is really hard for UUID to be same but there still
        # are some possibility.
        while job_folder.exists():
            job_id = str(uuid.uuid4())
            job_folder = Path(_JOBS_FOLDER) / job_id

        # create the folder
        job_folder.mkdir(parents=True, exist_ok=True)

        # initially there is no error
        data = { "job_id": job_id, "operation": operation, "filename": filename, "status": JobStatusEnums.WAITING_FOR_UPLOAD.value, "error": None}

        # write the job as json file
        job_file = job_folder / "job_data.json"
        with open(job_file, "w", encoding="utf-8") as file:
            logger.info("File write: %s", file)
            json.dump(data, file, indent=2)

        logger.info("Created %s job with id: %s", operation, job_id)

        return jsonify({ "job_id": job_id, "status": JobStatusEnums.WAITING_FOR_UPLOAD.value}), 201
    # otherwise, return error to the user
    else:
        return jsonify({"error": {"code" : ErrorEnums.INVALID_REQUEST.value,
                        "message": ErrorEnums.INVALID_REQUEST.value}}), 400

# taking path variable from url
# solution is from https://stackoverflow.com/questions/21921903/get-variables-parsed-from-flask-url

# Return HTTP 200 with job_id, operation, filename, status, and
# error (null unless FAILED); unknown job returns 404.
@server.route("/api/jobs/<job_id>/run", methods=["POST"])
def run_job(job_id):
    global request_id

    assert job_id == request.view_args['job_id']

    job_file = Path(_JOBS_FOLDER) / job_id / "job_data.json"

    if not job_file.exists():
        return jsonify({"error": {"code": "NOT_FOUND", "message": f"Job {job_id} not found"}}), 404


    job_data:dict = {}
    with open(job_file, "r", encoding="utf-8") as file:
        job_data:dict = json.load(file)
    
    file_path = Path(_JOBS_FOLDER) / job_id / job_data.get("filename")

    if not file_path.exists():
        return jsonify({"error": {"code": "NOT_FOUND", "message": f"File for job {job_id} not found"}}), 404

    # send request to the RPCWorker from server
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((_RPC_WORKER_HOST, _RPC_WORKER_PORT))

        # job_id is already unique, why would we need a new request_id?
        with request_lock:
            request_id += 1
        
        payload = {"request_id": request_id,
                   "job_id": job_data.get("job_id"),
                   "operation": job_data.get("operation"),
                   "input_file": str(file_path)
        }

        # Send JSON payload
        sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))

        response:dict = json.loads(recv_json(sock))

        if response.get("ok"):
            return jsonify({ "job_id": job_id, "status": JobStatusEnums.PROCESSING.value}), 200
        else:
            return jsonify({ "job_id": job_id, "status": JobStatusEnums.FAILED.value}), 400

    except Exception as e:
        logger.error("Error while running the job for %s", job_id)
        return jsonify({"error": {"code": JobStatusEnums.FAILED.value, "message": f"Failed to run job {job_id}"}}), 409
    finally:
        if sock is not None:
            # socket work is done
            sock.close()

@server.route("/api/jobs/<job_id>", methods=["GET"])
def get_job_info_by_id(job_id):
    assert job_id == request.view_args['job_id']

    job_file = Path(_JOBS_FOLDER) / job_id / "job_data.json"

    if not job_file.exists():
        return jsonify({"error": {"code": "NOT_FOUND", "message": f"Job {job_id} not found"}}), 404

    with open(job_file, "r", encoding="utf-8") as file:
        logger.info("Getting job info: %s", job_id)
        try:
            data = json.load(file)
            return jsonify(data)
        except Exception as e:
            return jsonify({"error": {"code": "INVALID_JSON", "message": f"How is that even possible?"}}), 500

@server.route("/api/jobs/<job_id>/result", methods=["GET"])
def get_job_status_by_id(job_id):
    assert job_id == request.view_args['job_id']

    job_file = Path(_JOBS_FOLDER) / job_id / "job_data.json"

    if not job_file.exists():
        return jsonify({"error": {"code": "NOT_FOUND", "message": f"Job {job_id} not found"}}), 404

    with open(job_file, "r", encoding="utf-8") as file:
        try:
            job_data = json.load(file)
        except Exception:
            return jsonify({"error": {"code": "INVALID_JSON", "message": "Failed to parse job data."}}), 500

    operation = job_data.get("operation")
    report_filename = "text_report.json" if operation == "text_report" else "csv_report.json"
    report_file = Path(_JOBS_FOLDER) / job_id / report_filename

    if not report_file.exists():
        return jsonify({"error": {"code": "NOT_READY", "message": f"Result for job {job_id} is not ready"}}), 409

    with open(report_file, "r", encoding="utf-8") as file:
        try:
            result = json.load(file)
        except Exception:
            return jsonify({"error": {"code": "INVALID_JSON", "message": "Failed to parse report data."}}), 500

    return jsonify({
        "job_id": job_id,
        "status": job_data.get("status"),
        "result": result,
        "report_filename": report_filename,
    }), 200