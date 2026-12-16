from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 5180


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_request(self, code="-", size="-"):
        if str(code) >= "400":
            super().log_request(code, size)


class Server(ThreadingHTTPServer):
    request_queue_size = 128


if __name__ == "__main__":
    print("http://127.0.0.1:%d/web/" % PORT, flush=True)
    Server(("127.0.0.1", PORT), partial(Handler, directory=ROOT)).serve_forever()
