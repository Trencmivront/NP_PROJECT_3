# example codes used from week9 (06b-flask-restAPI-client)
import requests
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
        body : dict = response.json()

        if (response.ok):
            logger.info(f"Response from server: {body}")
            return body.get("operations")
        
        logger.error("Error while fetching data from the server.")
        return list({})

    def create_job(self, operation, basename) -> dict:
        api = self.base_url + "/api/jobs"
        logger.info("Sending request to %s", api)

        data = {"operation": operation, "filename": basename}

        response = requests.post(api, json=data)
        body : dict = response.json()
        
        if(response.status_code == 201):
            logger.info(f"Response from server: {body}")
            # return only data part of the body
            return body
        
        logger.error("Error while sending request to the server.")
        return body

    def run_job(self, job_id) -> dict:
        """Starts the operation for a job with id.
        
        Args:
            job_id: UUID string of the job to start.
        """

        api = self.base_url + f"/api/jobs/{job_id}/run"
        logger.info("Sending request to %s", api)

        response = requests.post(api)
        body : dict = response.json()

        if(response.ok):
            logger.info(f"Response from server: {body}")
            return body

        logger.error("Error while fetching data from the server.")
        return body

    def get_job_status(self, job_id) -> dict:
        """Gets the status of a job with id.
        
        Args:
            job_id: UUID string of the job.
        """

        api = self.base_url + f"/api/jobs/{job_id}"
        logger.info("Sending request to %s", api)

        response = requests.get(api)
        body : dict = response.json()

        if(response.ok):
            logger.info(f"Response from server: {body}")
            return body

        logger.error("Error while fetching data from the server.")
        return body

    def get_job_result(self, job_id) -> dict:
        """Gets the result of a job with id.
        
        Args:
            job_id: UUID string of the job.
        """

        api = self.base_url + f"/api/jobs/{job_id}/result"
        logger.info("Sending request to %s", api)

        response = requests.get(api)
        body : dict = response.json()

        if(response.ok):
            logger.info(f"Response from server: {body}")
            return body

        logger.error("Error while fetching data from the server.")
        return body