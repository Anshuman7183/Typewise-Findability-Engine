"""Open the website on this computer: python -m sifarish.show_site

Shows site/data.json if it has been built, otherwise the sample data. Ctrl+C stops it.
"""

import functools
import http.server
import webbrowser

from . import settings


class Quiet(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # always show the newest build
        super().end_headers()

    def log_message(self, *args):
        pass


def main(port=8000):
    built = (settings.SITE_DIR / "data.json").exists()
    address = f"http://localhost:{port}/" + ("" if built else "?sample")
    handler = functools.partial(Quiet, directory=str(settings.SITE_DIR))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"{'Real data' if built else 'Sample data'}: {address}\nPress Ctrl+C to stop.")
        webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.")


if __name__ == "__main__":
    main()
