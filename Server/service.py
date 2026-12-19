"""Run behind a TLS reverse proxy with request and connection limits."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import Popen, PIPE
from threading import Lock
import json
import os

arbiter = Popen([str(Path(__file__).with_name("arbiter").resolve())],
                stdin=PIPE, stdout=PIPE)
lock = Lock()


def exchange(payload):
    with lock:
        try:
            arbiter.stdin.write(payload + b"\n")
            arbiter.stdin.flush()
            reply = arbiter.stdout.readline()
        except BrokenPipeError:
            reply = None
        if not reply:
            os._exit(1)  # Restart the whole container if the arbiter dies.
        return reply


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/match":
            return self.send_error(404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2048 or self.headers.get_content_type() != "application/json":
                return self.send_error(400)
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                return self.send_error(400)
            reply = exchange(json.dumps(payload, allow_nan=False).encode())
        except (ValueError, RecursionError):
            return self.send_error(400)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)


if __name__ == "__main__":
    ThreadingHTTPServer((os.environ.get("LISTEN", "127.0.0.1"), 9000), Handler).serve_forever()
