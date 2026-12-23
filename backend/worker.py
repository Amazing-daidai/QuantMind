import signal
from threading import Event


if __name__ == "__main__":
    stopped = Event()
    signal.signal(signal.SIGTERM, lambda *_: stopped.set())
    signal.signal(signal.SIGINT, lambda *_: stopped.set())
    print("Worker idle", flush=True)
    stopped.wait()
