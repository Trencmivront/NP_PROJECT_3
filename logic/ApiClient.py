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

        api = self.base_url + "/api/operations"
        logger.info("Sending request to %s", api)

        response = requests.get(api)
        if (response.ok):
            body : dict = response.json()
            logger.info(f"Response from server: {body}")
            return body.get("operations", [])
        
        logger.error("Error while fetching data from the server.")
        return []

    # TODO: implement Client logic

    def create_job(self, operation, basename) -> dict:
        api = self.base_url + "/api/jobs"
        logger.info("Sending request to %s", api)

        data = {"operation": operation, "filename": basename}

        response = requests.post(api, json=json.dumps(data))
        if(response.ok):
            body : dict = response.json()
            logger.info(f"Response from server: {body}")
            return body
        
        logger.error("Error while fetching data from the server.")
        return []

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