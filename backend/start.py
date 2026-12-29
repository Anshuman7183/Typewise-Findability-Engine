"""Start the website and the live checker together: python -m backend.start

The page finds the checker's address in checker.json. Ctrl+C stops both.
"""

import socket
import threading

import uvicorn

from sifarish import show_site

from . import settings
from .main import create_app


def free_socket(port):
    """The first free port from `port` on. Without SO_REUSEADDR, so two programs never share it."""
    for number in range(port, port + 10):
        place = socket.socket()
        try:
            place.bind((settings.HOST, number))
            return place
        except OSError:
            place.close()
    raise SystemExit(f"Ports {port} to {port + 9} are all in use.")


def start_checker(site_port, port=settings.PORT):
    """Run the checker next to the site. Returns its address."""
    place = free_socket(port)
    origins = [f"http://{name}:{site_port}" for name in ("localhost", "127.0.0.1")]
    # No request log, and no error log, because it could hold what a visitor wrote.
    config = uvicorn.Config(create_app(origins), access_log=False, log_level="critical")
    threading.Thread(target=uvicorn.Server(config).run, args=([place],), daemon=True).start()
    address = f"http://localhost:{place.getsockname()[1]}"
    print(f"Live checker: {address}")
    return address


if __name__ == "__main__":
    show_site.main(start_checker=start_checker)
