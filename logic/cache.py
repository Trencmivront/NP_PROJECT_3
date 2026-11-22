#NOTE: This is the same file I've been using in my projects.
from .logger import get_logger

logger = get_logger("cache")

frame_list = []

# Here I decided to implement pop-push operations of stack (I wrote "queue" before. Sorry for that, I mixed them a for a bit.)

def pop():
    length = len(frame_list)
    if(length > 0):
        popped = frame_list.pop(length - 1)
        logger.debug(f"Popped frame from cache: {getattr(popped, '__name__', popped)}")

def push(value):
    frame_list.append(value)
    logger.debug(f"Pushed frame to cache: {getattr(value, '__name__', value)}")

def get_last_frame():
    """ 
    Returns the last frame from list.

    Pop the last used frame before using this function. """
    length = len(frame_list)
    if(length > 0):
        return frame_list[length - 1]
