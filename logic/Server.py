# example codes used from week9 (06a-flask-restAPI-server)
from flask import Flask, request, jsonify, json
from logic.customenums import *

server = Flask("server")

def start(host="0.0.0.0", port=5000):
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
    """Creates a job and sends the generated id to the user."""
    data = request.get_json()
    operation:str = data.get("operation")
    filename:str = data.get("filename")

    if(operation == "text_report" and filename.endswith(".txt")):
        # TODO: generate an unique id for this job
        return jsonify({ "job_id": "", "status": JobStatusEnums.WAITING_FOR_UPLOAD.name})

    elif(operation == "csv_summary" and filename.endswith(".csv")):
        # TODO: generate an unique id for this job
        return jsonify({ "job_id": "", "status": JobStatusEnums.WAITING_FOR_UPLOAD.name})
    # otherwise, return error to the user
    else:
        return jsonify({"error": {"code" : ErrorEnums.INVALID_REQUEST.name,
                        "message": ErrorEnums.INVALID_REQUEST.value}})

# taking path variable from url
# solution is from https://stackoverflow.com/questions/21921903/get-variables-parsed-from-flask-url
@server.route("/api/jobs/<job_id>/run", methods=["POST"])
def run_job(job_id):
    assert job_id == request.view_args['job_id']

@server.route("/api/jobs/<job_id>", methods=["GET"])
def get_job_info_by_id(job_id):
    assert job_id == request.view_args['job_id']

@server.route("/api/jobs/<job_id>/result")
def get_job_status_by_id(job_id):
    assert job_id == request.view_args['job_id']