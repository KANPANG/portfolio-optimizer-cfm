"""Launch a desktop-only instance on an available loopback port."""

import socket, sys, webbrowser, threading
from pathlib import Path
import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))
from server import create_app

if __name__ == "__main__":
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}/"
        print("Portfolio Lab | Open", url, flush=True)
        if "--no-browser" not in sys.argv:
            threading.Timer(0.7, webbrowser.open, args=(url,)).start()
        uvicorn.Server(
            uvicorn.Config(create_app(desktop=True), proxy_headers=False)
        ).run(sockets=[sock])
