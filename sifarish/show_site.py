"""Open the website on this computer: python -m sifarish.show_site

Shows site/data.json if it has been built, otherwise the sample data. Add --sample to see
the sample data anyway. Ctrl+C stops it. The published site has no sample data.
"""

import argparse
import functools
import http.server
import webbrowser

from . import settings


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, data_path, **kwargs):
        self.data_path = data_path
        super().__init__(*args, **kwargs)

    def translate_path(self, path):
        if path.split("?")[0] == "/data.json":
            return str(self.data_path)
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # always show the newest build
        super().end_headers()

    def log_message(self, *args):
        pass


def main(argv=None, port=8000):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sample", action="store_true", help="show the invented sample data")
    built = settings.SITE_DIR / "data.json"
    real = built.exists() and not parser.parse_args(argv).sample
    handler = functools.partial(Handler, directory=str(settings.SITE_DIR),
                                data_path=built if real else settings.SAMPLE_PATH)
    address = f"http://localhost:{port}/"
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"{'Real data' if real else 'Sample data'}: {address}\nPress Ctrl+C to stop.")
        webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.")


if __name__ == "__main__":
    main()
