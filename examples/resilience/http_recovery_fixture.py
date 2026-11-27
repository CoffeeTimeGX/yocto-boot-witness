"""Loopback HTTP dependency for a bounded 503-to-200 recovery trial."""
import argparse
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


def emit(**event):
    print(json.dumps(event, separators=(",", ":")), flush=True)


class Dependency(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(1)

    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path != "/dependency":
            self.respond(404, b"unknown endpoint\n")
            return
        self.server.seen += 1
        unavailable = self.server.seen <= self.server.fail_first
        status = 503 if unavailable else 200
        emit(event="request", number=self.server.seen, status=status,
             elapsed_ms=round((time.monotonic() - self.server.started) * 1000))
        self.respond(status, b"temporarily unavailable\n" if unavailable else b"ready-42\n")

    def respond(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def run(args):
    with HTTPServer(("127.0.0.1", args.port), Dependency) as server:
        server.seen = 0
        server.fail_first = args.fail_first
        server.started = time.monotonic()
        # Deadline includes idle time. A connected peer gets a short I/O timeout.
        deadline = server.started + args.seconds
        emit(event="ready", url=f"http://127.0.0.1:{server.server_port}/dependency")
        while server.seen < args.requests:
            left = deadline - time.monotonic()
            if left <= 0:
                break
            server.timeout = min(left, 0.2)
            server.handle_request()
        emit(event="stopped", requests=server.seen)
        return 0 if server.seen > args.fail_first else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fail-first", type=int, default=2)
    parser.add_argument("--requests", type=int, default=5)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    if not 0 <= args.fail_first < args.requests <= 1000:
        parser.error("require 0 <= --fail-first < --requests <= 1000")
    if not 1 <= args.seconds <= 600 or not 0 <= args.port <= 65535:
        parser.error("require 1..600 seconds and a valid port")
    try:
        return run(args)
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
