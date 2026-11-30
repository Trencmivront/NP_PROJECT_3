import socket
import threading
import json
import csv
import math
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pathlib import Path
from logic.include import *
from logic.customenums import *

from logic.logger import get_logger

logger = get_logger("RPCWorker")

_JOBS_FOLDER = "data/jobs"
_TXT_REPORT_FILE_NAME = "text_report.json"
_CSV_REPORT_FILE_NAME = "csv_report.json"

class RPCWorker():
    def __init__(self, host="127.0.0.1", port=5002):
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
            self.host = host
            self.port = port
    
            self.closed = False
            self._lock = threading.RLock()
    
    def start(self):
        """Starts the RPCWorker server"""
        self.sock.bind((self.host, self.port))
        self.sock.listen()
        while True:
            try:
                client, addr = self.sock.accept()
            except OSError:
                with self._lock:
                    if self.closed:
                        logger.info("Exiting RPCWorker loop.")
                        return
                raise

            with self._lock:
                if self.closed:
                    # error sent to the client by exception in FileTransferClient
                    logger.info("Exiting RPCWorker loop.")
                    client.close()
                    return
            
            # create a new work thread for each client
            threading.Thread(target=self.client_handler, args=(client,), daemon=True).start()

    def client_handler(self, sock):
        """Handles server requests.
        
        Runs the work based on the operation type. Writes results to disk and sends a simple data to the server."""
        try:
            response: dict = json.loads(recv_json(sock))
            input_file = response.get("input_file")

            if not input_file or not Path(input_file).is_file():
                logger.info("Invalid path for request: %s", response.get("request_id"))
                request = {
                    "request_id": response.get("request_id"),
                    "ok": False,
                    "error": {"code": ErrorEnums.INVALID_REQUEST.value, "message": "Given path is invalid."},
                }
                sock.sendall((json.dumps(request) + "\n").encode("utf-8"))
                return

            # read the contents of the job_data
            job_data_file = Path(_JOBS_FOLDER) / str(response.get("job_id")) / "job_data.json"

            with open(job_data_file, "r", encoding="utf-8") as file:
                job_data: dict = json.load(file)

            # update the contents
            job_data["status"] = JobStatusEnums.PROCESSING.value
            # write the contents back
            with open(job_data_file, "w", encoding="utf-8") as file:
                json.dump(job_data, file, indent=2)

            operation = response.get("operation")
            result = self.txt_work(file_path=input_file) if operation == "text_report" else self.csv_summary(file_path=input_file)

            if result is not None:
                with open(job_data_file, "r", encoding="utf-8") as file:
                    job_data = json.load(file)

                job_data["status"] = JobStatusEnums.COMPLETED.value
                with open(job_data_file, "w", encoding="utf-8") as file:
                    json.dump(job_data, file, indent=2)

                request = {
                    "request_id": response.get("request_id"),
                    "ok": True,
                    "report_name": _TXT_REPORT_FILE_NAME if operation == "text_report" else _CSV_REPORT_FILE_NAME,
                }
                sock.sendall((json.dumps(request) + "\n").encode("utf-8"))
            else:
                request = {
                    "request_id": response.get("request_id"),
                    "ok": False,
                    "error": {"code": ErrorEnums.INVALID_CSV.name, "message": ErrorEnums.INVALID_CSV.value},
                }
                sock.sendall((json.dumps(request) + "\n").encode("utf-8"))
        except Exception as e:
            logger.error("Error handling client request: %s", e)
        finally:
            try:
                sock.close()
            except Exception as e:
                logger.error("Error while closing the connection: %s", e)

    def txt_work(self, file_path:str) -> dict:

        with open(file_path, "r", encoding="utf-8") as file:
            file_contents = file.read()
            # get the line array count
            line_count = len(file_contents.splitlines())
            # get the length of word array
            word_count = len(file_contents.split())

            character_count = len(file_contents)

            result = {"line_count": line_count, "character_count": character_count, "word_count": word_count}
            folder = Path(file_path).parent

            report_file = folder / _TXT_REPORT_FILE_NAME

            with open(report_file, "w", encoding="utf-8") as file:
                logger.info("File write: %s", report_file)
                json.dump(result, file, indent=2)

            return result

    def csv_summary(self, file_path:str) -> dict:
        """Reads a CSV file and writes a column-wise summary report to disk.
        
        Args:
            file_path: Path to the csv file."""
        header = None
        rows = []

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                reader = csv.reader(file, strict=True)
                for record in reader:
                    if not record:
                        continue
                    if header is None:
                        header = [name.strip() for name in record]
                    elif len(header) != len(record):
                        # return None and let blocks handle sending error
                        logger.warning("Record data length is not equal to header length.")
                        return None
                    else:
                        rows.append(record)

            if header is None:
                return None
        except Exception as e:
            logger.warning("Error in csv_summary: %s", e)
            return None

        # list for holding all summaries
        summaries = []
        for col_idx, name in enumerate(header):
            col_values = [row[col_idx] for row in rows]
            non_empty_count = sum(1 for v in col_values if v)

            numbers = []
            all_finite_numbers = len(col_values) > 0
            # check if there are any infinite numbers
            for value in col_values:
                try:
                    number = Decimal(value)
                except (InvalidOperation, ValueError):
                    all_finite_numbers = False
                    break
                if not number.is_finite():
                    all_finite_numbers = False
                    break
                numbers.append(number)

            if all_finite_numbers:
                mean = (sum(numbers) / Decimal(len(numbers))).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                summary = {
                    "column": name,
                    "value_count": len(numbers),
                    "min": json_number(min(numbers)),
                    "max": json_number(max(numbers)),
                    "mean": json_number(mean),
                }
            else:
                # at least one number is not finite
                summary = {
                    "column": name,
                    "non_empty_count": non_empty_count,
                }

            summaries.append(summary)

        # result body
        result = {
            "data_row_count": len(rows),
            "columns": summaries,
        }
        report_file = Path(file_path).parent / _CSV_REPORT_FILE_NAME
        with open(report_file, "w", encoding="utf-8") as file:
            logger.info("File write: %s", report_file)
            json.dump(result, file, indent=2)

        return result
        
    def close(self):
        """Closes the file rpc server."""
        with self._lock:
            self.closed = True
        self.sock.close()


def json_number(value: Decimal):
    """Takes a number and returns it as json formatted number.
    
    Infinite numbers are discarded.
    
    Args:
        value: The number to be converted to the json format."""
    
    as_float = float(value)
    # if the number is infinite, return None
    if not math.isfinite(as_float):
        return None
    # Keep whole values as integers; use floats for fractional values.
    if value == value.to_integral_value():
        return int(value)
    return as_float
