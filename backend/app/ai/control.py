import time, threading
from contextvars import ContextVar
from contextlib import contextmanager

class ExecutionStopped(Exception): pass
class DeadlineExceeded(ExecutionStopped): pass
class Cancelled(ExecutionStopped): pass

class Control:
    def __init__(self, seconds=180):
        self.deadline = time.monotonic() + seconds
        self.cancelled = threading.Event()
    def remaining(self):
        if self.cancelled.is_set(): raise Cancelled('Execution cancelled')
        remaining = self.deadline-time.monotonic()
        if remaining <= 0: raise DeadlineExceeded('Agent execution deadline exceeded')
        return remaining

current = ContextVar('execution_control', default=None)
@contextmanager
def use_control(control):
    token = current.set(control)
    try: yield
    finally: current.reset(token)

def remaining(default=120):
    control = current.get()
    return min(default, control.remaining()) if control else default
