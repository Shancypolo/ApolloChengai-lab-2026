#!/usr/bin/env python3
"""Serve the Still clock demo on localhost and open it in a browser."""

from __future__ import annotations

import argparse
import http.server
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class DemoHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)


def serve(start_port: int) -> None:
    port = start_port
    while port < start_port + 20:
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", port), DemoHandler)
            break
        except OSError as error:
            if error.errno not in (48, 98, 10048):  # Address already in use
                raise
            port += 1
    else:
        raise RuntimeError(f"No free localhost port found between {start_port} and {start_port + 19}.")

    url = f"http://127.0.0.1:{port}/"
    print(f"Still is running at {url}", flush=True)
    if not ARGS.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStill server stopped.", flush=True)
    finally:
        server.server_close()


parser = argparse.ArgumentParser(description="Launch the Still clock demo on localhost.")
parser.add_argument("--port", type=int, default=8765, help="starting localhost port (default: 8765)")
parser.add_argument("--no-browser", action="store_true", help="serve without opening a browser")
ARGS = parser.parse_args()

if __name__ == "__main__":
    serve(ARGS.port)
