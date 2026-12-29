"""Open the website on this computer: python -m sifarish.show_site

Shows site/data.json if it has been built, otherwise the sample data. Add --sample to see
the sample data anyway. To use the live checker on the page too, run python -m backend.start
instead. If another program uses port 8000, the next free one is taken.
Ctrl+C stops it. The published site has no sample data.
"""

import argparse
import functools
import http.server
import json
import webbrowser

from . import settings


class Handler(http.server.SimpleHTTPRequestHandler):
    checker = ""  # the address of the live checker on this computer, if it was started too

    def __init__(self, *args, data_path, **kwargs):
        self.data_path = data_path
        super().__init__(*args, **kwargs)

    def translate_path(self, path):
        if path.split("?")[0] == "/data.json":
            return str(self.data_path)
        if path.split("?")[0] == "/brands.json" and self.data_path == settings.SAMPLE_PATH:
            return ""  # real counts are never shown next to sample data
        return super().translate_path(path)

    def do_GET(self):
        if self.path.split("?")[0] != "/checker.json":
            return super().do_GET()
        # The address in the file is the public checker's, which answers only the public site.
        body = json.dumps({"address": self.checker}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # always show the newest build
        super().end_headers()

    def log_message(self, *args):
        pass


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False  # otherwise Windows lets two programs share one port
    request_queue_size = 50      # a page asks for many files at once; the usual 5 is too few


def open_server(handler, port):
    for number in range(port, port + 10):
        try:
            return Server(("127.0.0.1", number), handler)
        except OSError:  # another program is using it
            continue
    raise SystemExit(f"Ports {port} to {port + 9} are all in use.")


def main(argv=None, port=8000, start_checker=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sample", action="store_true", help="show the invented sample data")
    built = settings.SITE_DIR / "data.json"
    real = built.exists() and not parser.parse_args(argv).sample
    handler = functools.partial(Handler, directory=str(settings.SITE_DIR),
                                data_path=built if real else settings.SAMPLE_PATH)
    with open_server(handler, port) as server:
        address = f"http://localhost:{server.server_port}/"
        if start_checker:
            Handler.checker = start_checker(server.server_port)
        print(f"{'Real data' if real else 'Sample data'}: {address}\nPress Ctrl+C to stop.")
        webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.")


if __name__ == "__main__":
    main()
