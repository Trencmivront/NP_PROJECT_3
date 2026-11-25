import enum

class JobStatusEnums(enum.IntEnum):
    READY = 1
    PROCESSING = 2
    FAILED = 3
    COMPLETED = 4
    WAITING_FOR_UPLOAD = 5
    UPLOAD = 6
    DOWNLOAD = 7

class ErrorEnums(enum.StrEnum):
    INVALID_CSV = "Invalid csv file format."
    JOB_NOT_READY = "The job must be ready before proccessing."
    INVALID_REQUEST = "Unknown request from the client."
    FILE_SIZE_LIMIT_EXCEEDED = "File size limit is exceeded. (10mb)"
    JOB_NOT_FOUND = "Job not found for the operation."


