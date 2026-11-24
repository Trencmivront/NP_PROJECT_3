# example codes used from week9 (06a-flask-restAPI-server)
from flask import Flask, request, jsonify, json
from logic.customenums import *
from logic.logger import get_logger
import uuid
from pathlib import Path

# relative to root folder
_JOBS_FOLDER = "data/jobs"

server = Flask("server")
logger = get_logger("server")

def start(host="0.0.0.0", port=5000):
    """Starts the server.
    
    Args:
        host: hostname of the server.
        port: port of the server."""
    global server
    server.run(host=host, port=port)

# name, accepted extension, and description
@server.route("/api/operations", methods=["GET"])
def get_operations():
    """Returns existing job options."""

    with open("data/db.json", "r") as file:  
        return jsonify(json.load(file))

    return jsonify("")


@server.route("/api/jobs", methods=["POST"])
def create_job():
    """Checks if the selected file extension is valid for
    the selected job then generates a job id and sends to the user.
    
    Jobs are saved as json file for each job. Because there is no
    database and writing to same file has so many problems."""

    # get required values from request
    data = json.dumps(request.get_json())
    operation:str = data.get("operation")
    filename:str = data.get("filename")

    # for each case, we generate a job_id and return same response
    if((operation == "text_report" and filename.endswith(".txt"))
       or (operation == "csv_summary" and filename.endswith(".csv"))):
        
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
        data = { "job_id": job_id, "operation": operation, "filename": filename, "status": JobStatusEnums.WAITING_FOR_UPLOAD.name, "error": ""}

        # write the job as json file
        job_file = job_folder / "job_data.json"
        with open(job_file, "w", encoding="utf-8") as file:
            logger.info("File write: %s", data)
            json.dump(data, file, indent=2)

        logger.info("Created %s job with id: %s", operation, job_id)

        return jsonify({ "job_id": job_id, "status": JobStatusEnums.WAITING_FOR_UPLOAD.name})
    # otherwise, return error to the user
    else:
        return jsonify({"error": {"code" : ErrorEnums.INVALID_REQUEST.name,
                        "message": ErrorEnums.INVALID_REQUEST.value}})

# taking path variable from url
# solution is from https://stackoverflow.com/questions/21921903/get-variables-parsed-from-flask-url

# Return HTTP 200 with job_id, operation, filename, status, and
# error (null unless FAILED); unknown job returns 404.
@server.route("/api/jobs/<job_id>/run", methods=["POST"])
def run_job(job_id):
    assert job_id == request.view_args['job_id']

    job_file = Path(_JOBS_FOLDER) / job_id / "job_data.json"

    if not job_file.exists():
        return jsonify({"error": {"code": "NOT_FOUND", "message": f"Job {job_id} not found"}}), 404



@server.route("/api/jobs/<job_id>", methods=["GET"])
def get_job_info_by_id(job_id):
    assert job_id == request.view_args['job_id']

    job_file = Path(_JOBS_FOLDER) / job_id / "job_data.json"

    if not job_file.exists():
        return jsonify({"error": {"code": "NOT_FOUND", "message": f"Job {job_id} not found"}}), 404

    with open(job_file, "r", encoding="utf-8") as file:
        logger.info("Getting job info: %s", job_id)
        data = json.load(file)
        return jsonify(data)

@server.route("/api/jobs/<job_id>/result", methods=["GET"])
def get_job_status_by_id(job_id):
    assert job_id == request.view_args['job_id']