# example codes used from week9 (06b-flask-restAPI-client)
import requests
import json
from logic.logger import get_logger

logger = get_logger("ApiClient")

class ApiClient():
    """An api client to send requests to the job server.
    
    Base url is constructed from taken parameters and then
    used in all requests.
    
    Args:
        host: Hostname of the server. """
    def __init__(self, host:str="localhost", port:str="5000"):
        # construct base url
        self.base_url = "http://" + host + ":" + port

    def get_operations(self) -> list[dict] :
        """Sends request to the server and returns
        list of operations.
        
        Returns:
            list[dict] operations"""
        logger.info("Sending requet to")
        response = requests.get(self.base_url + "/api/operations")
        if (response.ok):
            body : dict = response.json()
            logger.info(f"Response from server: {body}")
            return body.get("operations", [])
        
        logger.error("Error while fetching data from the server.")

    # TODO: implement Client logic

    def run_job(self, job_id) -> dict:
        pass

    def get_job_status(self, job_id) -> dict:
        pass

    def get_job_result(self, job_id) -> dict:
        pass

    def upload_file(self, job_id, local_filepath, filename) -> dict:
        pass

    def download_report(self, job_id, report_filename, save_path) -> dict:
        pass